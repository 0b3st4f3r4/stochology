# Inference and Evidence

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology CH35 · MARTINGALE — Inference and Evidence">
  <defs>
    <linearGradient id="ch35-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <radialGradient id="ch35-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.24"/>
      <stop offset="48%" stop-color="#2563eb" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#e11d48" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ch35-triad-stroke" x1="18" y1="24" x2="110" y2="104" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="var(--logo-gold, #f59e0b)" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.85"/>
    </linearGradient>
    <linearGradient id="ch35-fill" x1="22" y1="30" x2="106" y2="98" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)" stop-opacity="0.26"/>
      <stop offset="48%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.26"/>
    </linearGradient>
    <linearGradient id="ch35-ink-curve" x1="20" y1="66" x2="108" y2="66" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-ink, #0f172a)"/>
      <stop offset="50%" stop-color="var(--logo-sub, #1d4ed8)"/>
      <stop offset="100%" stop-color="var(--logo-ink, #0f172a)"/>
    </linearGradient>
    <radialGradient id="ch35-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#475569"/>
    </radialGradient>
    <linearGradient id="ch35-gold-mira" x1="54" y1="48" x2="84" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="45%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </linearGradient>
    <radialGradient id="ch35-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#e2e8f0"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </radialGradient>
    <radialGradient id="ch35-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="ch35-ring-epi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <radialGradient id="ch35-core-epi" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="45%" stop-color="#3b82f6"/>
      <stop offset="100%" stop-color="#1d4ed8"/>
    </radialGradient>
    <linearGradient id="ch35-ring-vital" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6ee7b7"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
    <radialGradient id="ch35-core-vital" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#a7f3d0"/>
      <stop offset="45%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <linearGradient id="ch35-ring-gov" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <radialGradient id="ch35-core-gov" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="45%" stop-color="#f43f5e"/>
      <stop offset="100%" stop-color="#be123c"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#ch35-glow)"/>
    <line x1="20" y1="30" x2="108" y2="30" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.4" stroke-dasharray="4 2.5" stroke-linecap="round"/>
    <path d="M 22 94 L 38 82 L 50 88 L 66 64 L 78 70 L 94 30 L 106 24" stroke="var(--logo-blue, #2563eb)" stroke-width="3.0" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="22" cy="94" r="6.6" fill="url(#ch35-node-well)" stroke="url(#ch35-ring-epi)" stroke-width="2.4"/>
    <circle cx="22" cy="94" r="2.8" fill="url(#ch35-core-epi)"/>
    <circle cx="66" cy="64" r="6.6" fill="url(#ch35-node-well)" stroke="url(#ch35-ring-vital)" stroke-width="2.4"/>
    <circle cx="66" cy="64" r="2.8" fill="url(#ch35-core-vital)"/>
    <g>
      <circle cx="94.00" cy="30.00" r="6.90" fill="url(#ch35-gold-core)"/>
      <circle cx="94.00" cy="30.00" r="3.84" fill="url(#ch35-gold-mira)" stroke="#334155" stroke-width="0.96"/>
      <circle cx="94.00" cy="30.00" r="2.10" fill="url(#ch35-pupil)"/>
      <circle cx="92.80" cy="28.80" r="0.96" fill="#ffffff"/>
      <circle cx="95.14" cy="31.14" r="0.42" fill="#ffffff" fill-opacity="0.72"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PART III · FOUNDATIONS OF JUDGMENT</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH35 · MARTINGALE</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="18.5" font-weight="800" letter-spacing="0.95">INFERENCE AND EVIDENCE</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#ch35-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0"/>
    <circle cx="400" cy="78" r="1.6" fill="var(--logo-blue, #2563eb)"/>
    <circle cx="415" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="415" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.2"/>
    <circle cx="415" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <circle cx="430" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0"/>
    <circle cx="430" cy="78" r="1.6" fill="var(--logo-blue, #2563eb)"/>
    <circle cx="445" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="460" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="475" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="490" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">VILLE INEQUALITY · ANYTIME-VALID OPTIONAL STOPPING · SEVERE CORROBORATION</text>
  </g>
  </svg>
</figure>

## By the end of this chapter you can

1. Separate a single summary number from the full range of plausible values compatible with the evidence, explaining why a wide range or an underpowered test never certifies safety (`P1`).
2. Explain in plain language what a *p*-value actually answers, why peeking repeatedly can inflate fixed-sample false alarms unless controlled by an anytime-valid betting score, how post-data severity grades a fixed-sample test result, and why missing or unrandomized data leave permanent worst-case gaps (`P2`).
3. Distinguish group averages from individualized evidence against a person, measure how strong an unmeasured confounder would have to be to erase an observed association, and handle undecided regions near a cost line without faking certainty (`P3`).

*Reading paths:* Read Sections 1 to 6 straight through to [Worked chapter synthesis](#worked-chapter-synthesis) and the [Bridge](#bridge). That entire first pass stays in ordinary language with zero algebraic formulas or symbol tables. Turn to [Technical boundary reference](#technical-boundary-reference) (`A`–`E`) afterward whenever you want the symbol key, estimators, severity equations, *e*-process inequalities, Manski/Lee/Imbens–Manski/Peterson bounds, or confounding formulas, and then jump back to the [Bridge](#bridge).

## 1. Estimators and their procedural properties

Can a quiet-week water sample prove a factory discharge is harmless? Downstream of a factory, a municipal environmental-health team collects a small batch of grab samples on quiet weeks. When a standard statistical test comes back "not statistically significant," the plant's lawyer waves that printout as proof of safety, yet failing to spot a spike might simply reveal a net with holes too wide to catch a leak.

Records that already survived archive checks (`T3`) still face a second gate before turning into claims about the world (`T2`, linking evidence back to the physical world): testing every summary and interval hard enough that false point certainty cannot trigger **Collapse Proposition 1 (Blind Undersizing)**.

A statistical **estimator** is simply a recipe that turns collected records into a number or range. Compare two lab recipes trying to measure the true chemical load in the river across many repeated batches: one recipe consistently reads too low because its filter loses part of every sample, while a second recipe hits the right center on average yet bounces wildly high or low whenever one muddy bottle enters the batch. Trustworthiness therefore lives not inside one lucky dataset, but in how the **recipe behaves across repeated draws** under clean rules, judged against a concrete **expected error penalty** (also called expected loss, pricing how badly wrong guesses hurt):

- **Bias:** Does the recipe systematically drift too high or too low on average across many repeated samples compared with the true quantity?
- **Variance:** Across parallel samples of the same size drawn by the exact same rule, how widely do the recipe's answers bounce from sample to sample around their average?
- **Admissibility:** Even when a recipe improves one metric, is it strictly beaten everywhere else? Under a stated error penalty, a rule is **admissible** only when no rival recipe achieves expected error at least as small in every conceivable state of the world while scoring strictly lower expected error in at least one state.

A bare midpoint estimate without its uncertainty tells only half the story, and many real-world questions cannot narrow down to a single point at all. When an inspector takes a fixed batch of identical, independent yes-or-no water tests, the total count of positive readings keeps all the real signal about contamination, while the exact arrival order of positives and negatives holds leftover noise. Averaging any raw estimator across all different arrival orders that share that same total positive count leaves the average untouched while shaking out leftover order-based bounce (**Rao 1945**, the **Rao–Blackwell theorem**): whenever you hold a finite-variance estimator alongside such a lossless **sufficient statistic**, conditioning on that summary never increases variance, and **strictly reduces variance** whenever the original estimator still varied across noise outside that summary. Even inside tidy smooth models (where likelihood curves shift smoothly rather than snapping at moving hard edges), **C. R. Rao (1945)** and **Harald Cramér** established a lower limit on how small any unbiased recipe's bounce can get (**Cramér–Rao bound**), set by **Fisher information** (squaring and averaging how steeply log-likelihood curves shift when the true pollutant level moves, measuring how sharply data separate nearby candidates). Yet whenever selective participation, dropouts, or unmeasured third causes enter the room, no clever algebra shrinks uncertainty to a point: the whole **identification region** of still-compatible answers is itself the honest scientific finding.

## 2. Confidence intervals and interval width as finding

When a lab publishes a **confidence interval** around a pollutant reading at a chosen long-run **nominal coverage** target (the procedure's advertised repeat-capture rate), construction tries each candidate concentration and keeps every candidate that a fixed two-sided test would not rule out at that error budget (**test inversion**). In everyday policy, three misunderstandings turn that helpful tool upside down:

1. **Not a probability about one finished box:** The true downstream concentration is a fixed quantity in the river, not a coin still spinning in midair. Once a specific batch is collected and the brackets are printed, either those brackets caught the truth or they missed; the pre-set capture rate grades the **procedure** (guaranteeing at least that advertised capture target across clean repetitions when assumptions hold), never the odds that one already-printed box landed on target.
2. **Position and width together tell the safety story:** People often shrug off a wide interval as mere "messy noise." In truth, whenever an interval spans all the way from harmless trace levels past a dangerous threshold into harm, **its reach across that boundary proves the archive cannot tell safety from harm**. Printing only the midpoint hides that deadlock.
3. **Nominal coverage depends on the model:** Textbook interval percentages break down if unaccommodated **heavy tails** (extreme chemical spikes appearing far more often than mild bell-curve fluctuations predict), readings inside one week or site echoing each other without adjustment, or selective dropouts violate the assumed curve.

## 3. P-values, statistical power, and Mayo's severity principle

When a printout announces a ***p*-value**, keep strictly clear what narrow question it actually answers: *assuming no real harm difference exists over the upstream baseline (testing a "no-harm" alarm null, and assuming the background statistical model fits), how often would random luck alone produce a reading at least as extreme as the one we just saw?* It is **never** the chance that the harmless baseline is true, and never `1` minus the chance that danger exists.

Barely failing to trigger an alarm in a tiny, weak survey is **never a certificate of safety**. Left near the alarm cutoff, bare non-rejection leaves harmless truth and missed hazard looking identical, what philosopher of science **Deborah Mayo** calls **"bad evidence, no test"** (**Mayo 2018**). **Statistical power** is the pre-data ability of a probe to ring loudly when a specific harm truly exists. A test built too weakly to fail when wrong is institutional theater, not safety assurance.

To grade what data actually justify *after* results arrive, **Mayo (1996; 2018)** formulated the **Severity Principle** (presupposing that residual and model checks look cleanly for leftover unexplained patterns and pass first; **Spanos 2021**). The contrast stays clear without algebraic formulas:

- **Pre-data power** asks before sampling: if real downstream harm sat right on a concrete dangerous benchmark, how often would our chosen cutoff catch it?
- **Post-data severity** plugs the **exact score we actually saw** into the question *after* the test finishes, judged directly against the specified harm benchmark rather than merely the alarm cutoff. To test a **safety claim** that pollution sits *at or below* a physical harm limit, severity asks: if true pollution actually sat *worse than* that safety cap (just past the dangerous boundary), how often would a repetition have scored *even less favorable to safety* (more alarming) than our actual sample did? Conversely, to test an **exceedance claim** that pollution *exceeds* a threshold, severity asks how often a repetition would score *lower* (less favorable to exceedance) if truth sat right on or below that threshold.

Trace carefully what happens on the river printout when a small team with weak sampling power fails to cross the alarm line. A bare non-rejection close to the cutoff (or right near zero difference in a tiny sample) means even a genuinely dangerous leak had a big chance of looking just like that sample without tripping the alarm, so claiming safety carries **low severity**: silence proves the probe was dull, never that the water is clean. Contrast that borderline miss with an unusually clean sample far on the safe side of the alarm line: if seeing a reading **at least that clean** would be very rare when true harm sat at the **specific benchmark probed**, post-data severity supports safety strictly against that benchmark size (and remember a small sample that can rule out a major toxic spill can still easily miss a subtle breach sitting just above the safety cap). High severity means a specific claim survived a probe genuinely capable of exposing it where it could fail. Mayo also notes that severity grades the rigor of **probing** on specified flaws, distinct from a personal Bayesian degree of belief (**Mayo 2018**).

### Anytime-valid inference, e-processes, and Ville's inequality

What if a plant monitor checks river samples every Monday and stops the campaign the first week a conventional *p*-value dips below an alarm cutoff, or peeks repeatedly until noise gives the verdict management wants? Unadjusted repeated peeks at optional stopping times can inflate fixed-sample false-alarm limits, and a fixed-horizon post-data severity score grades only the fixed plan under which data were sampled without repairing unadjusted peeking across weeks.

To preserve honest error control **no matter when you peek or stop** (**anytime-valid inference**), sequential testing switches from fixed-horizon *p*-values to a running betting wealth rule called an ***e*-process** (**Howard et al. 2021; Ramdas et al. 2023**). Start with a stake of `1` credit and multiply it week by week according to how surprising each new reading looks against the "no-harm" baseline, strictly obeying a conditional fairness rule: given *everything seen up through last week*, the average multiplier expected next week if no harm truly exists may never exceed `1`. By **Jean Ville's (1939)** inequality, no fair no-harm baseline can systematically beat big odds forever: the chance of *ever* multiplying a starting unit stake past a high alarm barrier (`1` divided by the error budget) at any stopping moment never exceeds that chosen error budget. Crossing that barrier rings an alarm **for harm**; quiet weeks that fail to cross simply leave the alarm un-rung and **never certify safety**.

For an analyst monitoring several pre-specified ways of framing the harm test from the start, registering a fixed family of prospectively valid null betting rules up front, updating each week using only information already available up to that moment, and monitoring their combined average wealth prevents hindsight peeking from inflating false alarms (**Ramdas et al. 2023**; retroactive relabeling cannot repair past unadjusted peeking). Crucially, that mathematical combination governs prospectively fixed betting rules under one common null; whenever peeking exposes a broken framing and forces a revised hypothesis, **this chapter's workflow rule** (motivated by **Lakatos's (1970)** distinction between progressive and degenerating problemshifts, rather than a formal *e*-process theorem) requires closing the old run and collecting fresh out-of-sample evidence for the revised hypothesis. Under practical team attention limits, `T2` runs detailed severity curves and multi-variant diagnostics offline off-shift so real-time displays stay uncluttered if an urgent survival halt fires. Note cleanly that this **forward sequential *e*-process** monitors accumulating evidence over time against a threshold, totally distinct from Section 6's **retrospective confounding *E*-value**.

## 4. Underdetermination and Manski partial-identification bounds

One of the sharpest boundaries in statistics separates **sampling noise** from **non-identification**. Sampling bounce shrinks when you gather more independent draws; **non-identification refuses to vanish even if your spreadsheet holds infinite rows**, because the missing links belong to what the design never observed in the first place.

Econometrician **Charles Manski (1989; 1990; 2003)** showed how to bracket an unknown gap rigorously without inventing convenient background stories. Compare downstream health symptoms between exposed households (`treated`) and unexposed households (`untreated`) when assignment was never randomized. Under **consistency** (each household's recorded outcome is the outcome belonging to whichever group it actually experienced), you see exposed outcomes only for exposed households and unexposed outcomes only for unexposed households, never both on the same household at once. When illness status spans `[0, 1]` and reporting within each observed group is complete:

- For the unobserved **treated** outcomes of untreated people, fill in `0` at the lowest extreme and `1` at the highest extreme.
- For the unobserved **untreated** outcomes of treated people, do the reverse: fill in `1` when building the lowest gap and `0` when building the highest gap.

Notice the bracing result: distinguish the global outcome scale (`0` to `1` per household) and global treatment-effect scale (`negative 1 to positive 1` across any possible world) from the **archive-specific bracket** you get once the records already collected stay fixed. Filling only the unobserved counterfactual blanks while holding seen outcomes locked produces an **archive bracket of constant width `1`** under complete within-group reporting, regardless of how many rows you collect or what share got exposed; whenever observations also drop out within either arm, those extra gaps stretch that archive bracket **at least as wide, and usually wider** ([Reference C](#c-manski-partial-identification-lee-trimming-imbensmanski-ci-and-peterson-bounds-section-4)).

How can analysts tighten intervals narrower than worst-case? By **Manski's Law of Decreasing Credibility** (**Manski 2003; Ho & Rosen 2015/2016**), every extra tightening buys smaller width strictly by spending harder-to-verify assumptions. **Francesca Molinari (2020)** separates those assumptions cleanly into **non-refutable assumptions** (such as assuming within each group with positive response that unseen outcomes match seen outcomes on average, which those observed records alone cannot test or catch) and **refutable assumptions** (such as pairing **randomized assignment** and complete follow-up with the claim that exposure never worsens illness anywhere: if the **population illness risk** under exposure exceeds the population illness risk under control, reality clashes with that combined restriction and collapses the identified set to empty, whereas in a finite sample, random allocation alone can still produce a positive raw sample difference even when monotonicity holds, so finite data must still account for sampling uncertainty).

Two concrete refinements show how bounded intervals tighten or interact with random sample noise:

- **Asymmetric dropout in a clean trial (Lee 2009):** Even when treatment was randomized cleanly, suppose more participants in the treated group stay through follow-up than in the control group. Under **monotone retention** (no specific person who would stay observed under control would instead drop out if exposed) and continuous outcome spreads, **David Lee (2009)** trims the **excess retained share** strictly from the higher-retention treated group, clipping once from the top edge and once from the bottom edge to match the lower retention rate. The upper and lower trims bracket the range precisely because we do not know which treated survivors would still have stayed measured under control. Crucially, those Lee bounds apply **strictly to the always-observed subgroup** (people who would stay measured under *either* assignment) and cannot extrapolate to the full community without separate transport assumptions across subgroups. Similarly, when a competing biological event hides the outcome of interest over time (such as death from heart failure striking before chronic kidney damage can develop), **Peterson (1976)** asks who would have developed kidney damage if the competing cause could not strike first, deriving worst-case bounds on each single-cause survival curve from observed cause-specific risks, and pairing fixed single-cause curves via worst-case joint bounds rather than faking exact independent hazard curves.
- **Sampling bounce on top of a wide range (Imbens & Manski 2004):** Why do wide identification intervals not need full two-sided random safety margins padded onto *both* ends at the exact same time? A marble guaranteed to sit somewhere inside a wide wooden plank can touch the left edge or the right edge, never both edges simultaneously. When estimated lower and upper edges fluctuate predictably in large samples and stay reliably ordered, **Guido Imbens and Charles Manski (2004)** calibrated an adaptive margin that starts at standard two-sided width when the plank shrinks to a point and smoothly relaxes toward a tighter one-sided margin as the plank grows wider than the random noise. Crucially, that narrower adaptive band covers **where the single true parameter sits** (`pointwise coverage inside the interval`), whereas covering the **entire unknown set at once** can be guaranteed asymptotically by combining two full one-sided margins (with edge-ordering refinements verified in **Stoye 2009; Stoye 2021**).

## 5. Epigraphy and legal standards of proof

Historians deciphering weathered ancient stone inscriptions built an exact discipline for refusing to counterfeit missing evidence: under the **Leiden Convention** (**van Groningen 1932**), editors wrap restored guesses inside square brackets (`[abc]`) and mark lost letters of known or unknown span with brackets and dots or dashes (`[...]`, `[---]`), preserving an explicit classical warning dagger (*crux desperationis*) for hopelessly corrupt passages rather than quietly printing smooth fabricated words as original stone. Honest archives behave the exact same way when records stop.

Law supplies the mirror warning against confusing a **group average** with **proof against one person**. In **L. Jonathan Cohen's (1977)** **Gatecrasher Paradox**, suppose every single one of a rodeo stadium's `1,000` seats is occupied while only `499` paid tickets exist on the books (**Cohen 1977**). From those stipulated counts, `501` un-ticketed spectators out of `1,000` filled seats left the crowd share **just over half** entering without paying, clearing a simple coin-flip odds threshold (often called civil "preponderance of the evidence," far below criminal proof anchored qualitatively by **William Blackstone's (1765–1769)** maxim that sparing ten guilty people is better than convicting one innocent). Yet no court could legitimately fine an arbitrary spectator from that naked crowd count alone. Why? Not because anyone doubted the stadium ledger (`499` tickets across `1,000` seats), but because there is **zero individualized proof** tying *that person* to climbing the fence. Drawing conceptually on **John Maynard Keynes's (1921)** **weight of argument**, Reference D builds a **chapter-proposed diagnostic index** combining **non-redundant independent individualized evidence** against a reference count (so copying the same ledger twice adds zero independent weight, unlike distinct witness or gate records, and echoing **Meng (2018)**'s warning that a large raw count alone does not erase selection error whenever data-quality correlation and spread keep their error product away from zero): bare population ratios carry zero individualized case weight and block blaming one person from group rates alone.

## 6. Confounding sensitivity, vital precaution, and undecided intervals

### Confounding sensitivity: Doll, Hill, and the E-value

Waiting decades for textbook randomized trials before guarding health is often impossible and dangerous when observational clues keep mounting. In their landmark 1950 lung-carcinoma case-control study, **Richard Doll and Austin Bradford Hill (1950)** carefully tested selection, recording, and interviewer distortions plus reverse causation, concluding that smoking is *"a factor, and an important factor, in the production of carcinoma of the lung"* and writing that they could not *"envisage any common cause"* explaining both smoking habits and lung tumors, while honestly noting that observational records alone cannot automatically exclude every unmeasured background factor.

The **Advisory Committee to the Surgeon General (1964)** answered that quantitative objection using **Jerome Cornfield's** minimum-strength bound: comparing disease chances via a **risk ratio** (how many times more likely illness is in the exposed group than the unexposed group), an unmeasured hidden factor can erase a strong apparent link *only* if that hidden factor connects strongly with **both** the exposure *and* the disease simultaneously. **Peng Ding and Tyler J. VanderWeele** later generalized that bound into the retrospective ***E*-value** (**Ding & VanderWeele 2016; VanderWeele & Ding 2017**, conceptually distinct from Section 3's forward sequential betting ***e*-process**). Read as a symmetric benchmark for one hidden factor or a combined set of hidden confounders, a risk ratio close to `1` takes almost no hidden link to explain away (at ratio `1`, there is no excess risk left to erase, so the benchmark sits at `1` itself), whereas every risk ratio strictly above `1` demands an even larger shared double link (and even skewed unequal links must jointly clear that bounding bar). Because no plausible mid-century hidden factor cleared Cornfield's bar against **Doll and Hill's (1950)** heavy-smoking gradient, causal inference stood firm in that report without pretending observational data prove zero residual confounding (**Advisory Committee to the Surgeon General 1964**). Yet by **Manski's Law of Decreasing Credibility** (**Manski 2003; Molinari 2020**), even a huge *E*-value audits **only single-channel unmeasured confounding**; it can never fix systematic mis-measurement of outcomes or `Not askable` exclusions dropped completely out of the file (`T3`).

Finally, **scientific proof for symmetric knowledge** differs sharply from **vital precaution against irreversible harm**. Waiting until the lower edge of an **Imbens–Manski** interval climbs strictly clear of a strict evidentiary bar makes full sense before claiming a clean scientific discovery or blaming someone. Demanding that exact same strict bar before taking cheap, easily reversible safety steps when runaway damage could leave too little time to recover ignores this chapter's biological analogy from **Canguilhem (1943/1966)** (contrasting living organismic adaptability to changing shocks against rigid obedience to a fixed statistical norm, without turning vital philosophy into an institutional decision formula).

### When the region is honest and the decision is empty

> **Where the model breaks in practice (Domain boundary):** Whenever honest evidence supports an identification interval over a **shared time horizon**, do not pretend a raw pollutant or illness interval becomes a monetary loss interval merely by drawing a cost line. Conversion requires **bearer-tagged action benefit and harm ranges** in compatible units alongside the explicit candidate actions (`shut down or filter now`, `leave operations as-is`, or `run a short reversible targeted check`), showing **who pays abatement costs** and **who absorbs any displaced harm**. Enforce three **admissibility gates** before comparing options: reversibility, intact survival headroom (recognizing that leaving status-quo contamination running can also exhaust headroom), and consent from neighborhoods that would bear spillover risk (if any gate fails, or if harms refuse conversion onto one common ledger, retain disparate harms separately and refuse scalar regret ranking). Act decisively when the entire supported action benefit sits safely above cost, hold off when the entire supported range sits safely below cost, and **inside a straddle zone** refuse both fake point certainty and rigid **maximin** paralysis (ranking each action strictly by its single worst possible payoff regardless of avoidable regret, a general moral critique in **Harsanyi 1975** while keeping Harsanyi's practical concession where cardinal utilities and detailed interpersonal comparisons remain unavailable). Instead, this chapter's guarded protocol treats a straddle strictly as **permission (never mandate)** to evaluate **minimax regret** across **already-admissible** actions: within each possible true state, compare every admissible action against the best admissible choice in that state, then pick the admissible option whose largest shortfall across states is smallest.

### Worked chapter synthesis

*Trace the same municipal river-runoff case from Sections 1–6 straight through before deciding whether to restrict the plant's discharge:*

1. **Test the "safe printout" before trusting the average (Sections 1–3):** Check whether the plant's clean-water claim came from an imprecise or biased grab-sample recipe (Section 1) and whether the confidence interval around downstream illness or toxin readings crosses a dangerous harm threshold (Section 2). Verify leftover residual patterns pass model diagnostics (**Spanos 2021**), then distinguish which stopping design governed sampling: under a fixed sample plan, check **post-data severity (`SEV`, Mayo 2018)** against a concrete physical harm limit so an underpowered borderline miss cannot masquerade as clean water; under weekly monitoring, fixed-horizon *p*-values from past peeking cannot be salvaged retroactively by swapping labels, so deploy a **prospectively specified**, conditionally fair forward ***e*-process** (**Ville 1939; Howard et al. 2021; Ramdas et al. 2023**) updated week by week using only information then available across pre-registered variants (and under **this chapter's workflow rule**, motivated by **Lakatos 1970**, close the run and collect fresh out-of-sample data if framing breaks).
2. **Bracket unmeasured selection and dropout before shrinking noise (Section 4):** Separate random week-to-week sample bounce from structural non-identification by setting missing `[0, 1]` individual outcomes to their worst-case extremes before subtracting arms to bracket the exposed-minus-unexposed effect (**Manski**), tightening via **Lee** trimming (strictly for the always-observed group under monotone retention) or **Peterson** competing-risk bounds only where their assumptions visibly hold (**Molinari 2020**), and pair sampling bounce via **Imbens–Manski** adaptive intervals (**Stoye 2009; 2021**) for the parameter itself.
3. **Separate neighborhood averages from individual blame and gate undecided checks (Sections 5–6):** Refuse to fine an individual downstream facility from neighborhood base rates alone without non-redundant individualized evidence (**Cohen 1977; Keynes 1921; Meng 2018**), and check whether any observed illness gradient survives single-channel confounding sensitivity (Cornfield via **Surgeon General 1964**; **Ding & VanderWeele 2016; VanderWeele & Ding 2017**). When converted bearer-tagged benefit bounds still straddle cost over a shared horizon, filter candidate checks first: if an upstream valve diversion check would shift toxin plumes onto unconsenting neighborhoods or exhaust survival headroom, exclude it immediately as inadmissible; even when the valve check clears reversibility, headroom, and consent, check next whether all remaining bearer-tagged benefits and harms sit on one defensible **common ledger** over that shared horizon (if disparate harms such as customary river use cannot defensibly convert into monetary cleanup units, keep those harms separate and refuse scalar regret ranking). Only when both admissibility and a defensible common ledger hold does the straddle **optionally permit (never mandate)** comparing eligible options (`wait`, `valve check`, `full shutdown`) under this chapter's minimax-regret rule (avoiding general moral maximin per **Harsanyi 1975**, alongside **Canguilhem's (1943/1966)** biological adaptability analogy).

> **Practice audit (no answer key):** Take one real or workplace claim citing "no significant difference," "statistically proven effect," or "robust to hidden bias" used to back a rule. On the world plane, what concrete harm boundary actually matters physically regardless of statistical significance? On the archive plane, which sampling or stopping design generated the readout (fixed-sample severity against a harm limit, or a conditionally fair anytime-valid betting process under repeated peeks), and how wide do worst-case missing-data bounds remain? On the institutional plane, does any action against individuals rely on individualized evidence rather than group base rates alone, who bears any shifted risk, and does every candidate probe pass reversibility, survival headroom, and consent before regret ranking runs?

### Technical boundary reference

#### Symbol concordance across Sections 1–6

| Symbol | Role | Distinct From |
| :--- | :--- | :--- |
| $E\_t$ vs. $E\text{-value}$ | Forward *e*-process wealth (§3, B) | Confounding $E$-value (§6, E) |
| $\delta\_{\min}$, $q\_{\mathrm{trim}}$, $h$ | Harm benchmark ($\delta\_{\min}>0$, §3), Lee trim (§4) | Individual claim $h$ (§5, D); share $p$ (§4) |
| $(x,h)$, $n\_0$, $V(x,h)$ | Case record, scale $n\_0>0$, diagnostic weight in $[0,1)$ (§5, D) | $\mathbb{P}(\text{liable})$; Manski arm $d$ |
| $c\_\alpha \equiv c\_{\mathrm{IM}}$ vs. $z\_{1-\alpha/2}$ | Pointwise Imbens–Manski critical value (§4, C) | Full-set critical value $z\_{1-\alpha/2}$ |
| $\hat{\sigma}\_L,\hat{\sigma}\_U$ vs. $\mathrm{SE}$ | Endpoint **standard deviations** in $\mathrm{CI}\_{1-\alpha}^{\theta\_0}$ (§4, C) | Standard errors $\hat{\sigma}\_{L/U}/\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}$ |
| $n\_{\mathrm{eff}}^{\mathrm{var}}$, $n\_{\mathrm{eff}}^{\mathrm{case}}$, $n\_{\mathrm{Meng}}$ | Variance (§3–4) vs. case count (§5) | Meng index $n\_{\mathrm{eff}}(\bar{\rho})$ (Ch. 34) |

#### A. Procedural estimators, Fisher–Rao floor, and interval width (Sections 1–2)

- **Bias, variance, admissibility, Cramér–Rao & Rao–Blackwell (Rao 1945; Cramér):** For $\hat{\theta}$ targeting $\theta^\ast$: bias $B(\hat{\theta}):=\mathbb{E}\_{\theta^\ast}[\hat{\theta}]-\theta^\ast$; finite variance $\mathrm{Var}(\hat{\theta}):=\mathbb{E}[(\hat{\theta}-\mathbb{E}[\hat{\theta}])^2]$. Under loss $\ell$, $\hat{\theta}$ is **admissible** iff no rival $\tilde{\theta}$ satisfies $\mathbb{E}\_\theta[\ell(\tilde{\theta},\theta)]\le\mathbb{E}\_\theta[\ell(\hat{\theta},\theta)]$ for all $\theta$ with strict inequality at some $\theta$. Under regularity allowing differentiation under the integral (excluding parameter-dependent supports like $\mathrm{Unif}[0,\theta]$) and Fisher information $I(\theta)=\mathbb{E}\_\theta[(\partial\_\theta\log f(X;\theta))^2]>0$, unbiased estimators obey **Cramér–Rao**: $\mathrm{Var}\_\theta(\hat{\theta})\ge 1/I(\theta)$ (attainable by efficient rules). For finite-variance $\hat{\theta}$ and sufficient statistic $T$, writing $\tilde{\theta}:=\mathbb{E}[\hat{\theta}\mid T]$ and decomposing $\hat{\theta}=\tilde{\theta}+(\hat{\theta}-\tilde{\theta})$ gives zero cross-expectation and **Rao–Blackwell**:
  $$\mathrm{Var}\_\theta(\hat{\theta}) = \mathrm{Var}\_\theta(\tilde{\theta}) + \mathbb{E}\_\theta\bigl[\mathrm{Var}\_\theta(\hat{\theta} \mid T)\bigr],$$
  so $\mathrm{Var}\_\theta(\tilde{\theta})\le\mathrm{Var}\_\theta(\hat{\theta})$, strictly iff $\mathbb{E}\_\theta[\mathrm{Var}\_\theta(\hat{\theta}\mid T)]>0$.
- **Confidence intervals ($\alpha\in(0,1)$):** Inverting a two-sided level-$\alpha$ test yields nominal coverage $\mathbb{P}\_{\theta^\ast}(\theta^\ast\in\mathrm{CI}(X))\ge 1-\alpha$ across repetitions under model assumptions; heavy tails, clustering, or selective dropout break it.

#### B. Severity, anytime-valid e-processes, and Ville's inequality (Section 3)

- **Post-data Severity (`SEV`, Mayo 1996; 2018; Spanos 2021):** After residual and assumption checks pass (Spanos 2021), let unbiased Gaussian $\hat{\delta}$ satisfy $\mathrm{Var}(\hat{\delta})=\sigma^2/n\_{\mathrm{eff}}^{\mathrm{var}}$ ($\sigma>0$, $n\_{\mathrm{eff}}^{\mathrm{var}}=n/\mathrm{DEFF}\_{\mathrm{total}}>0$, random-effects proxy; unmodeled selection uses Ref C) with $T(X)=\hat{\delta}\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}/\sigma$ and standard normal CDF $\Phi$. For **exceedance** $\delta>\delta\_{\mathrm{crit}}$, $\mathrm{SEV}(\delta>\delta\_{\mathrm{crit}};x\_0)=\mathbb{P}(T(X)\le T(x\_0)\mid\delta=\delta\_{\mathrm{crit}})$. For alarm null $H\_0:\delta\le 0$ vs. $H\_1:\delta>0$ at $\alpha\in(0,1/2)$ ($z\_{1-\alpha}>0$), evaluating **safety** $\delta\le\delta\_{\min}$ ($\delta\_{\min}>0$) upon non-rejection ($T(x\_0)\le z\_{1-\alpha}$) gives:
  $$\mathrm{Power}(\delta\_{\min}) = 1 - \Phi\!\left(z\_{1-\alpha} - \frac{\delta\_{\min}\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}}{\sigma}\right), \qquad \mathrm{SEV}\bigl(\delta \le \delta\_{\min};\mkern3mu x\_0\bigr) = 1 - \Phi\!\left(T(x\_0) - \frac{\delta\_{\min}\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}}{\sigma}\right).$$
  Both lie in $(0,1)$, with $\mathrm{SEV}\ge\mathrm{Power}(\delta\_{\min})$ (equality at $T(x\_0)=z\_{1-\alpha}$). Near $T(x\_0)\approx 0$ as $n\_{\mathrm{eff}}^{\mathrm{var}}\to 0^+$, $\mathrm{SEV}\to 1/2$ (no safety warrant); $T(x\_0)\ll 0$ raises `SEV` even under modest power. Fixed-sample `SEV` cannot repair optional stopping.
- ***e*-processes & Ville's inequality (Ville 1939; Howard et al. 2021; Lakatos 1970; Ramdas et al. 2023):** Adapted to $(\mathcal{F}\_t)\_{t\ge 0}$, $E\_t\ge 0$ with $E\_0\le 1$ and $\mathbb{E}\_P[E\_\tau]\le 1$ for every stopping time $\tau$ and null $P\in\mathcal{P}\_0$ (e.g. $E\_t=\prod\_{i=1}^t L\_i$, $L\_i\ge 0$, $\mathbb{E}\_P[L\_i\mid\mathcal{F}\_{i-1}]\le 1$) obeys:
  $$\mathbb{P}\_P\left(\sup\_{t \ge 1} E\_t \ge \frac{1}{\alpha}\right) \le \alpha \qquad (\alpha \in (0, 1)).$$
  Crossing $1/\alpha$ rejects $\mathcal{P}\_0$ (signaling harm); failing to cross certifies nothing. Averaging $K\_{\max}+1$ **prospectively specified** $\mathcal{P}\_0$-valid processes, $\bar{E}\_t:=\frac{1}{K\_{\max}+1}\sum\_{k=0}^{K\_{\max}}E\_t^{(k)}$ ($K\_{\max}\in\mathbb{N}\_0$), preserves stopping-bound level $\le\alpha$ for crossing $\bar{E}\_t\ge 1/\alpha$ (distinct from unadjusted single components); predictable step-by-step betting tweaks stay valid only under unchanged $\mathcal{P}\_0$. Post-hoc reframing invokes this chapter's workflow rule (motivated by **Lakatos 1970**): close the run and collect fresh out-of-sample data rather than claiming Lakatos or Ramdas et al. proved a holdout theorem.

#### C. Manski partial identification, Lee trimming, Imbens–Manski CI, and Peterson bounds (Section 4)

- **Manski ATE bounds (Manski 1989; 1990; 2003; Ho & Rosen 2015/2016; Molinari 2020):** Under $Y=Y(D)$, $D\in\{0,1\}$, $p=\mathbb{P}(D=1)\in(0,1)$, $Y(1),Y(0)\in[y\_{\min},y\_{\max}]$ ($y\_{\min}\le y\_{\max}$), and observation $R\in\{0,1\}$ with $p\_{\mathrm{obs},d}=\mathbb{P}(R=1\mid D=d)\in[0,1]$ ($p\_{\mathrm{obs},d}\bar{Y}\_{\mathrm{obs},d}:=\mathbb{E}[RY\mid D=d]=0$ if $p\_{\mathrm{obs},d}=0$):
  1. *Non-randomized, full response on $[0,1]$ ($a=\mathbb{E}[Y\mid D=1],b=\mathbb{E}[Y\mid D=0]$):* $\mathbb{E}[Y(1)]\in[ap,ap+1-p]$, $\mathbb{E}[Y(0)]\in[b(1-p),b(1-p)+p]$, so $\mathrm{ATE}\in[ap-p-b(1-p),\,ap+(1-p)-b(1-p)]$, constant width $1$ (generally $y\_{\max}-y\_{\min}$).
  2. *Unconfounded $D\perp(Y(1),Y(0))$ with dropout:* $L\_d^{\mathrm{M}}=p\_{\mathrm{obs},d}\bar{Y}\_{\mathrm{obs},d}+(1-p\_{\mathrm{obs},d})y\_{\min}$ and $U\_d^{\mathrm{M}}=p\_{\mathrm{obs},d}\bar{Y}\_{\mathrm{obs},d}+(1-p\_{\mathrm{obs},d})y\_{\max}$ yield $\mathrm{ATE}\in[L\_1^{\mathrm{M}}-U\_0^{\mathrm{M}},\,U\_1^{\mathrm{M}}-L\_0^{\mathrm{M}}]$, width $(y\_{\max}-y\_{\min})[(1-p\_{\mathrm{obs},1})+(1-p\_{\mathrm{obs},0})]$.
  3. *Non-randomized + dropout:* width weakens ($\ge$) to $(y\_{\max}-y\_{\min})[1+p(1-p\_{\mathrm{obs},1})+(1-p)(1-p\_{\mathrm{obs},0})]$.
  Manski's Law of Decreasing Credibility (Manski 2003) and Molinari (2020) separate non-refutable restrictions (e.g. equal observed/missing means inside each positive-response arm) from refutable ones (e.g. $D\perp(Y(1),Y(0))$ plus $Y(1)\le Y(0)$ under full response collapses to $\emptyset$ if $\mathbb{E}[Y\mid D=1]>\mathbb{E}[Y\mid D=0]$).
- **Lee (2009) & Peterson (1976):** Under $D\perp(Y(1),Y(0),R(1),R(0))$, $0<p<1$, monotone retention $R(1)\ge R(0)$ a.s., and continuous $Y(1)$ with $p\_T:=p\_{\mathrm{obs},1}\ge p\_C:=p\_{\mathrm{obs},0}>0$, trimming excess fraction $q\_{\mathrm{trim}}=(p\_T-p\_C)/p\_T\in[0,1)$ from upper vs. lower quantiles of $Y\mid D=1,R=1$ (swap arms if $R(0)\ge R(1)$) sharply bounds ATE **only on $\{R(1)=R(0)=1\}$** (requiring transport assumptions to generalize). For dependent competing risks ($j=1,2$) with subdistributions $F\_j^\ast(t)=\mathbb{P}(T\le t,J=j)$ and $S(t)=\mathbb{P}(T>t)=1-\sum\_j F\_j^\ast(t)$, **Peterson (1976)** bounds each latent marginal survival $S\_j(t)$:
  $$S(t) \le S\_j(t) \le 1 - F\_j^\ast(t) \qquad (j = 1, 2),$$
  while fixed marginals $(S\_1(t),S\_2(t))$ satisfy Fréchet–Peterson bounds $\max(0,S\_1(t)+S\_2(t)-1)\le S(t)\le\min(S\_1(t),S\_2(t))$.
- **Imbens–Manski CI (Imbens & Manski 2004; Stoye 2009; 2021):** For $\theta\_U\ge\theta\_L$ ($\hat{\Delta}=\hat{\theta}\_U-\hat{\theta}\_L\ge 0$), uniform joint asymptotic normality of $(\hat{\theta}\_L,\hat{\theta}\_U)$ without superefficiency, uniformly consistent non-degenerate endpoint **standard deviations** $\hat{\sigma}\_L,\hat{\sigma}\_U>0$ ($\hat{\sigma}\_{\max}=\max(\hat{\sigma}\_L,\hat{\sigma}\_U)$), variance-effective count $n\_{\mathrm{eff}}^{\mathrm{var}}>0$, and bound-ordering / never-empty pre-testing regularity (Stoye 2009; 2021), the adaptive interval (with standard normal CDF $\Phi$) attains uniform **asymptotic** pointwise coverage $\ge 1-\alpha$ ($\alpha\in(0,1/2)$) for $\theta\_0\in[\theta\_L,\theta\_U]$ via $c\_\alpha\equiv c\_{\mathrm{IM}}$:
  $$\mathrm{CI}\_{1-\alpha}^{\theta\_0} = \left[\hat{\theta}\_L - c\_\alpha\frac{\hat{\sigma}\_L}{\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}},\mkern5mu \hat{\theta}\_U + c\_\alpha\frac{\hat{\sigma}\_U}{\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}}\right], \qquad \Phi\!\left(c\_\alpha + \frac{\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}\mkern2mu\hat{\Delta}}{\hat{\sigma}\_{\max}}\right) - \Phi(-c\_\alpha) = 1 - \alpha.$$
  With $r=\sqrt{n\_{\mathrm{eff}}^{\mathrm{var}}}\hat{\Delta}/\hat{\sigma}\_{\max}$: $r=0\implies c\_\alpha=z\_{1-\alpha/2}$, $r\to\infty\implies c\_\alpha\to z\_{1-\alpha}$; **asymptotic** whole-set coverage uses $z\_{1-\alpha/2}$ via union bound (distinct from finite-sample exact calibration).

#### D. Legal proof, Blackstone ratios, and individualized case weight (Section 5)

- **Gatecrasher Paradox & case weight (Cohen 1977; Blackstone 1765–1769; Keynes 1921; Meng 2018):** Stipulating $1{,}000$ occupied seats and $499$ tickets (**Cohen 1977**), un-ticketed prevalence is $501/1{,}000=0.501>1/2$ (odds $501:499$). In a stylized loss model with $k=C\_{\mathrm{FP}}/L\_{\mathrm{FN}}>0$, threshold $p^\ast\_{\mathrm{PK}}=C\_{\mathrm{FP}}/(C\_{\mathrm{FP}}+L\_{\mathrm{FN}})=k/(k+1)$ equals $1/2$ at $k=1$ and exceeds $1/2$ for $k>1$ (qualitatively echoing **Blackstone's (1765–1769)** *"ten guilty ... one innocent"* maxim, not a statutory probability). Drawing conceptually on **Keynes (1921)** and **Meng (2018)** (where large $n$ fails to erase selection bias when data-quality correlation and outcome spread stay nonzero), the chapter's diagnostic index $V(x,h)=n\_{\mathrm{eff}}^{\mathrm{case}}(x,h)/(n\_{\mathrm{eff}}^{\mathrm{case}}(x,h)+n\_0)$ ($n\_0>0$) counts non-redundant individualized items $n\_{\mathrm{eff}}^{\mathrm{case}}(x,h)\ge 0$ (not liability probability), assigning `0` to duplicates and naked base rates.

#### E. Cornfield, VanderWeele–Ding E-value, and minimax-regret vs. maximin (Section 6)

- **$E$-value & straddle rule (Doll & Hill 1950; Advisory Committee to the Surgeon General 1964; Ding & VanderWeele 2016; VanderWeele & Ding 2017; Harsanyi 1975; Canguilhem 1943/1966):** For risk ratio $\mathrm{RR}\ge 1$, unmeasured confounder (set) $U$ with $\mathrm{RR}\_{EU}:=\max\_u\mathbb{P}(U=u\mid E=1)/\mathbb{P}(U=u\mid E=0)$ and $\mathrm{RR}\_{UD}:=\max\_e\frac{\max\_u\mathbb{P}(D=1\mid E=e,U=u)}{\min\_u\mathbb{P}(D=1\mid E=e,U=u)}$ must satisfy $\frac{\mathrm{RR}\_{EU}\mathrm{RR}\_{UD}}{\mathrm{RR}\_{EU}+\mathrm{RR}\_{UD}-1}\ge\mathrm{RR}$ to fully explain $\mathrm{RR}$. Setting $\mathrm{RR}\_{EU}=\mathrm{RR}\_{UD}$ yields:
  $$E\text{-value} = \mathrm{RR} + \sqrt{\mathrm{RR}\mkern3mu(\mathrm{RR} - 1)} \qquad (\mathrm{RR} \ge 1),$$
  equaling $1$ at $\mathrm{RR}=1$, exceeding $\mathrm{RR}$ for $\mathrm{RR}>1$, and approaching $2\mathrm{RR}-1/2$ as $\mathrm{RR}\to\infty$. Use $\mathrm{RR}^\ast=1/\mathrm{RR}$ for $\mathrm{RR}\in(0,1)$. When both arm risks are small, $\mathrm{OR}$ approximates $\mathrm{RR}$; under common outcomes use $\mathrm{RR}=\mathrm{OR}/((1-p\_0)+p\_0\mathrm{OR})$ with baseline risk $p\_0$ ($\sqrt{\mathrm{OR}}$ is heuristic only; VanderWeele & Ding 2017). $E$-values audit **single-channel unmeasured confounding only**, never differential measurement bias or `Not askable` exclusions ($\pi\_i=0$). On a common-unit bearer-tagged straddle $[L\_t<C<U\_t]$ over a shared horizon, **minimax-regret** is optional permission (never forcing action or replacing consent) among admissible reversible acts with intact survival margin and consent, avoiding moral **maximin** (**Harsanyi 1975**, cardinal-limit caution), with **Canguilhem (1943/1966)** solely as biological analogy. See the [Bridge](#bridge) next.

## Bridge

At guard site `T2`, when an honest uncertainty interval straddles a cost threshold and neither side can honestly pretend certainty, how do uneven consequences of being wrong turn those undecided bounds into disciplined rules for action? [Decision, Loss, Threshold](36-decision-loss-threshold.md) builds those loss rules next at `T4`, grounded by post-data severity, anytime-valid *e*-processes, Manski and Imbens–Manski partial-identification intervals, individualized case weight, and confounding sensitivity.
