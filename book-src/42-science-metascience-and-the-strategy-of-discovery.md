# Science, Metascience, and the Strategy of Discovery

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology BOOK VI · CH42 · Science, Metascience, and the Strategy of Discovery">
  <defs>
    <linearGradient id="bk6-ch42-bar" x1="2" y1="78" x2="498" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#825b00"/>
      <stop offset="52%" stop-color="#f2cb4b"/>
      <stop offset="100%" stop-color="#825b00" stop-opacity="0.28"/>
    </linearGradient>
    <radialGradient id="bk6-ch42-glow" cx="50%" cy="50%" r="52%">
      <stop offset="0%" stop-color="#f2cb4b" stop-opacity="0.44"/>
      <stop offset="55%" stop-color="#f5efd8" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#825b00" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bk6-ch42-ray" x1="28" y1="66" x2="100" y2="66" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#f2cb4b"/>
      <stop offset="58%" stop-color="#825b00"/>
      <stop offset="100%" stop-color="#825b00" stop-opacity="0.85"/>
    </linearGradient>
    <radialGradient id="bk6-ch42-lens" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#f5efd8"/>
      <stop offset="100%" stop-color="#f2cb4b"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="50" fill="url(#bk6-ch42-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="#825b00" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.48"/>
    <circle cx="64" cy="66" r="30" stroke="#f2cb4b" stroke-width="1.6" stroke-opacity="0.88"/>
    <polygon points="50,40 78,66 50,92" fill="#f5efd8" fill-opacity="0.62" stroke="#825b00" stroke-width="1.8" stroke-linejoin="round"/>
    <line x1="24" y1="66" x2="50" y2="66" stroke="url(#bk6-ch42-ray)" stroke-width="2.4" stroke-linecap="round"/>
    <line x1="78" y1="66" x2="102" y2="48" stroke="#825b00" stroke-width="1.6" stroke-linecap="round"/>
    <line x1="78" y1="66" x2="104" y2="66" stroke="#f2cb4b" stroke-width="1.8" stroke-linecap="round"/>
    <line x1="78" y1="66" x2="102" y2="84" stroke="#825b00" stroke-width="1.4" stroke-dasharray="3 2" stroke-linecap="round"/>
    <circle cx="24" cy="66" r="4.6" fill="url(#bk6-ch42-lens)" stroke="#825b00" stroke-width="1.8"/>
    <circle cx="102" cy="48" r="3.4" fill="#f5efd8" stroke="#825b00" stroke-width="1.5"/>
    <circle cx="104" cy="66" r="4.2" fill="#f2cb4b" stroke="#825b00" stroke-width="1.6"/>
    <circle cx="102" cy="84" r="3.4" fill="#f5efd8" stroke="#825b00" stroke-width="1.4"/>
    <circle cx="60" cy="66" r="3.2" fill="#825b00"/>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="#825b00" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">BOOK VI · GREAT ARENAS</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH42 · DISCOVERY &amp; METASCIENCE</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="14.5" font-weight="800" letter-spacing="0.3">SCIENCE, METASCIENCE, AND THE STRATEGY OF DISCOVERY</text>
    <line x1="2" y1="78" x2="392" y2="78" stroke="url(#bk6-ch42-bar)" stroke-width="1.8"/>
    <circle cx="408" cy="78" r="6.2" stroke="#f2cb4b" stroke-width="1.6" stroke-dasharray="2.2 1.6"/>
    <circle cx="408" cy="78" r="3.8" fill="#f5efd8" stroke="#825b00" stroke-width="2"/>
    <circle cx="426" cy="78" r="2.2" fill="#f2cb4b"/>
    <circle cx="442" cy="78" r="2.2" fill="#f2cb4b"/>
    <circle cx="458" cy="78" r="3.8" fill="#f5efd8" stroke="#825b00" stroke-width="1.8"/>
    <circle cx="476" cy="78" r="2.2" fill="#f2cb4b"/>
    <circle cx="492" cy="78" r="3.8" fill="#825b00"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.4" font-weight="600" letter-spacing="0.48">SEVERE TESTS · FORKING PATHS · COLLIDERS · REPLICABILITY CUSTODY</text>
  </g>
  </svg>
</figure>

> Science is humanity's boldest institutional wager for aiming at an unseen world before consensus arrives, yet the machinery that produces papers, grants, and prizes obeys the same reactive pressures as every market and ministry. Discovery stays self-correcting only when its archives preserve raw failure, its protocols restrict post-hoc maneuvering, and its rewards never outrun severe error testing.

Imagine two prestige moments occurring inside the same research ecosystem. In the first, a celebrated cancer-biology paper sits atop hundreds of citations after announcing a dramatic tumor-shrinking mechanism in a flagship journal, yet an independent team attempting to repeat the exact experiment discovers that the raw measurements are unavailable, the computational code is missing, and the published methods omit critical bench steps required to launch the protocol without calling the original authors (Errington et al. 2021a). In the second, a predictive analytics team submits a model tuned across dozens of preprocessing variants against a shared benchmark dataset until one specification clears a celebrated threshold, genuinely sincere in believing they found real signal, unaware that adaptive data reuse quietly drained the holdout of statistical validity (Gelman & Loken 2014; Dwork et al. 2015).

Neither episode requires a villain falsifying spreadsheets in a locked basement. Both arise predictably when **scientific discovery** operates simultaneously as a craft for testing reality ($P\_1$), an archival custody network of data, code, protocols, and citations ($P\_2$), and a competitive institutional market allocating status, tenure, funding, and commercial capital ($P\_3$). Having examined how supply networks and high-hazard plants collapse when paper reassurance diverges from physical energy in [Industrial Supply Chains, Logistics, and High-Hazard Infrastructure](41-industrial-supply-chains-logistics-and-high-hazard-infrastructure.md), this chapter turns Stochology's microscope onto **science itself**.

Metascience is not cynicism about knowledge; it is strategic defense of the single institution capable of catching our deepest illusions before they turn into clinical harm, policy ruin, or brittle engineering. Three questions drive the chapter. First, how should philosophy of science guide a *strategy* of inquiry that balances rigorous testing against premature killing of bold new ideas? Second, how do norms, prestige markets, data-dependent analytical paths, publication filters, and Berkson colliders distort what enters the published Archive? Third, what institutional reforms rebuild replicability and severe testing without suffocating creative discovery?

---

## 1. Demarcation, Paradigms, and the Strategy of Discovery

Before testing scientific institutions, we need a clear line between empirical inquiry and insulated storytelling. Karl Popper (1959 [1934]) drew it through **falsifiability**: claims earn standing not from flattering confirmations, which flexible stories manufacture easily, but from exposure to observations capable of refuting them. Yet real laboratories never discard fertile frameworks on a single awkward point. Thomas Kuhn (1962) showed mature inquiry operating as **normal science** inside a **paradigm** supplying exemplars, instruments, and tight expectations; only persistent anomalies push disciplines into crisis and eventual **paradigm shift**.

Imre Lakatos (1968–1969; 1970) fused both insights by tracking **scientific research programmes** across time. A **negative heuristic** shields a **hard core** from immediate *modus tollens*, while a **protective belt** of auxiliaries absorbs adjustments. Shielding stays legitimate only while revisions stay **theoretically progressive** (predicting novel facts) and **empirically progressive** (confirming some). Otherwise, patches slide into what Lakatos (1968–1969) called "content-decreasing (linguistic) reinterpretation": a **degenerating** track growing busier as refutation risk shrinks.

Kitcher (1981) sharpened that diagnostic inside **explanatory unification**. True unification binds diverse cases under tight argument patterns; loosening filling instructions leaves nonlogical vocabulary **"idling,"** pretending to explain everything while constraining zero derivations. Conversely, Paul Feyerabend (1970) warned against killing immature rivals prematurely: **counter-induction** matters because bold ideas often clash with prevailing textbook instruments before their own tools mature. Without explicit sunset gates and external custody, however, pluralism excuses degeneration indefinitely. Strategic discovery therefore manages an **exploration–exploitation portfolio**: tight Kuhn–Lakatos severity inside high-prior normal science, paired with ring-fenced, explicitly labeled Feyerabendian exploratory tracks requiring independent validation before policy or clinical reliance.

---

## 2. The Moral Economy and Sociology of Scientific Fields

Epistemological rules do not enforce themselves in mid-air; living communities of researchers enforce or erode them. Robert K. Merton (1942) articulated the classic institutional ethos of modern science through four mutually reinforcing norms, remembered by the acronym **CUDOS**:

1. **Communalism (communism in Merton's original phrase):** scientific findings belong to the shared public archive rather than secret private fiefdoms, because hidden derivations cannot be independently checked or built upon.
2. **Universalism:** truth claims stand or fall by impersonal empirical criteria, never by the author's rank, nationality, institutional crest, or social status.
3. **Disinterestedness:** institutional accountability rewards getting reality right rather than defending pet doctrines, commercial sponsors, or personal vanity.
4. **Organized skepticism:** every finding faces structured scrutiny, replication, and critical cross-examination across disciplinary and personal lines before entering settled consensus.

Note the crucial distinction in scholarly lineage: these sociological norms belong to **R. K. Merton (1942)**, separate entirely from financial portfolio theory. And as R. K. Merton (1968) himself later recognized in naming the **Matthew effect**, real scientific communities routinely violate pure universalism: disproportionate recognition, funding, and editorial goodwill flow toward already eminent investigators and elite laboratories over lesser-known peers making comparable or prior discoveries.

Bourdieu (2004 [2001]) sharpened that sociological portrait by analyzing science as a competitive **field** governed by **symbolic capital**. Researchers compete intensely for priority, citations, prestige journals, grants, and institutional gates. Refusing both naive idealism and blunt relativism, Bourdieu (2004 [2001]) showed that scientific autonomy survives *only* when competitors must defeat rivals through shared instruments, transparent records, and mutual refutation. When prestige shortcuts bypass cross-checking, symbolic capital consumes epistemic capital.

Daston (1995) uncovered a subtler tension inside the **moral economy of science**: the shared practices governing which knowledge communities trust across distance. Quantification, Daston (1995) warned, "is necessarily a sieve," filtering local detail for portability; chasing "the cults of communicability and impartiality [again,] with or without accuracy" (Daston 1995) produces tidy universal metrics that coordinate distant committees even as real phenomena slip through the sieve.

Recall qualitatively the evolutionary mechanism analyzed in [Evolution, Niche Construction, and Red Queen Dynamics](14-evolution-niche-construction-and-red-queen-dynamics.md) and [Underdetermination, Partial Identification, and Severe Tests](19-underdetermination-partial-identification-and-severe-tests.md): Paul Smaldino and Richard McElreath (2016) demonstrated how institutional rewards tied to publication volume drive methodological rigor downward and inflate false discoveries via cultural selection, even in the presence of substantial replication efforts. Without repeating those simulation parameters or historical review numbers here, the strategic lesson cuts cleanly across Merton (1942; 1968), Bourdieu (2004 [2001]), and Daston (1995): **the moment prestige metrics reward dramatic novel stories over replicable archival custody, organized skepticism turns unprofitable and the field selects against its own stated ethos**.

---

## 3. Forking Paths, Adaptive Reuse, and Error-Statistical Discipline

Suppose every investigator sincerely rejects fabrication. Modern data-rich inquiry still harbors **unaccounted analytical flexibility**, named the **"garden of forking paths"** by Andrew Gelman and Eric Loken (2014). Between raw data and final test statistic sit dozens of defensible choices: outlier trims, covariates, transforms, subgroups, stopping rules, and highlighted endpoints. Choosing forks *after* peeking selects a winning path from a branching tree even when only one test prints.

As the Formal Note proves, $k$ independent binary forks spawn $2^k$ pipelines, driving family-wise false-positive odds toward certainty (Gelman & Loken 2014). **Adaptive data reuse** ruins standard holdouts even with fixed scoring formulas: Dwork et al. (2015) showed why repeatedly checking a validation split leaks information into feature and model tuning, and introduced the **reusable holdout** calibrated with differential-privacy noise inside a threshold-controlled verification channel.

Three methodological shields counter that drift:

1. **Multiverse and specification curve transparency (Steegen et al. 2016; Simonsohn, Simmons, & Nelson 2020).** Steegen et al. (2016) preserve the entire analytical **multiverse** visibly instead of collapsing choices into one average; Simonsohn, Simmons, and Nelson (2020) rank estimates across a **specification curve** with joint permutation tests against a correlated null.
2. **Error-statistical severe testing (Mayo 1996; 2018).** Deborah Mayo (1996; 2018) ties warrant to **severity**: data corroborate a claim only when they accord with it *and* the test would very likely have produced a less concordant result had the claim been false in a specified way. Weak noisy probes yield zero safety; forked searches let noise pass too easily.
3. **Arbitrary-dependence *e*-value control (Wang & Ramdas 2022).** Where correlated curves break classic *p*-value assumptions, the ***e*-BH** procedure (Wang & Ramdas 2022) controls false discovery rates using *e*-values under **arbitrary cross-hypothesis dependence**, provided cross-paper registry identifiers preserve the full hypothesis family rather than letting authors split related tests across separate papers.

How do these procedural breakdowns alter the credibility of the entire published record? John P. A. Ioannidis (2005) crystallized the structural warning through Bayes' rule: the **positive predictive value** (`PPV`, the probability that a nominally positive published finding represents a true effect) hinges not merely on a nominal significance threshold, but jointly on **pre-study odds** ($R\_{\mathrm{prior}}$), statistical power, the number of competing tested hypotheses, and **bias** ($u$, representing flexible design, selective reporting, or vested interest that turns negative probes into reported positives). Whenever pre-study odds are low, samples are small, and bias creeps upward, nominal significance stops guaranteeing truth.

Yet intellectual discipline cuts both ways, and **Steven N. Goodman and Sander Greenland (2007)** issued an essential corrective against reading Ioannidis (2005) as blanket skepticism: applying uniformly bleak bias shares across wildly diverse scientific domains collapses crucial differences between a confirmatory, tightly controlled randomized trial and a fishing expedition through noisy observational cohorts. As derived cleanly in the Formal Note, Ioannidis's (2005) equation is best deployed not as a cynical slogan claiming all science is false, but as a **sensitivity map** exposing exactly how rapidly `PPV` collapses once bias $u$ rises or pre-study odds $R\_{\mathrm{prior}}$ drop below the truth-majority threshold.

---

## 4. When Gatekeeping Bends the Evidence: Confounders and Berkson Colliders

Even flawless pre-registration and spotless statistical code fail when *institutional screening itself* warps the sample entering the published Archive. Scientists recognize confounding instinctively, yet routinely miss its twin geometric trap: **collider selection bias**, identified clinically in hospital fourfold tables by Berkson (1946) and mapped structurally inside causal directed acyclic graphs by Judea Pearl (2009).

![Confounder and Berkson collider causal DAGs](figures/fig-03-causal-dags.svg)

*Figure 1: Confounder (common cause, left) versus Berkson collider (common effect, right). Conditioning on a confounder $C$ blocks a spurious back-door path between $X$ and $Y$; conditioning on a collider $B$ opens a spurious association where none existed and can reverse even a genuine positive relationship.*

Read Figure 1 directly against the strategic landscape of scientific discovery:

- **The Confounder ($X \leftarrow C \to Y$, left panel):** suppose well-funded elite laboratories ($C$) simultaneously adopt slick computational software ($X$) and produce higher-rated clinical protocols ($Y$). Comparing software-using labs against unequipped peers mixes the software's true effect with underlying wealth, reagents, and statistical staffing. Here, failing to condition on the common cause $C$ fabricates a misleading association; adjusting properly for $C$ blocks the back-door path and removes the artifact (Pearl 2009).
- **The Berkson Collider ($X \to B \leftarrow Y$, right panel):** now reverse the arrows. Suppose **journal acceptance, grant award, regulatory priority, or replication eligibility** ($B$) selects projects based on *either* eye-catching novelty/effect size ($X$) *or* methodological rigor/institutional pedigree ($Y$), or on a weighted sum of both crossing a selective bar. Across the full universe of submitted manuscripts, novelty and rigor might be completely independent, or even positively correlated because careful teams build sharper designs. **Yet the instant we restrict our view to published or funded papers ($B = 1$), we have conditioned on a common effect!** Among accepted papers, a study that lacks extraordinary novelty usually had to compensate with towering rigor to clear the editorial gate; conversely, a sensational surprise gets rushed through despite thin blinding or tiny samples. Inside the published Archive, rigorous science suddenly looks duller and dramatic breakthroughs appear systematically sloppier, generating an artificial negative trade-off purely through editorial screening (Berkson 1946; Pearl 2009).

As proven algebraically in the Formal Note, collider selection does more than manufacture illusory negative links between unrelated traits. When a **strict gate** ($B = \gamma\_X X + \gamma\_Y Y + \varepsilon\_B$) screens two variables that actually share a *genuinely positive* causal relationship ($Y = \theta X + \eta$ with $\theta > 0$), tight screening ($\sigma\_B^2 \to 0$) **flips the observed correlation inside the selected archive strictly negative**. Think of what that implies for metascience, technology transfer, and venture diligence:

- Evaluating candidate drug targets solely inside papers published by prestige journals conditions on an extreme effect-size threshold, virtually guaranteeing subsequent replication shrinkage even before analytic bias enters (Ioannidis 2005; Errington et al. 2021b).
- Studying traits of "breakthrough winners" exclusively among funded startups or Nobel-shortlisted labs conditions on survival and prestige, inducing spurious negative associations between caution and ambition that vanish in the full risk pool.
- Comparing error rates across datasets curated only after a public controversy selects on dual extremes (notable claim plus public challenge), warping base-rate estimates unless auditors record the **denominator of unscreened attempts** sitting outside the spotlight.

In stoic archival discipline, **the unscreened denominator is priceless**. Registered Reports, pre-registration registries, and open archives of null findings do not merely prevent file-drawer suppression; they strip collider conditioning out of the scientific evidence base by recording studies *before* outcome magnitude opens or closes the publication gate.

---

## 5. Anatomy of the Replication Crisis: Preclinical Cancer Biology and Trial Reporting

Abstract debates about falsifiability and collider bias become impossible to dismiss once confronted with full-scale systematic replication audits. No modern empirical audit exposes the gap between published prestige ($P\_2$) and reproducible physical reality ($P\_1$) more thoroughly than the **Reproducibility Project: Cancer Biology**, reported across two landmark *eLife* publications (Errington et al. 2021a; Errington et al. 2021b).

Look first at **archival repeatability and execution** (Errington et al. 2021a, *eLife*, 10, e67995), which tracks every step *before* independent replications can even conclude:

| Audit Stage (Errington et al. 2021a; 2021b) | Exact Published Figure & Denominator | Structural Failure Layer Exposed |
| :--- | :--- | :--- |
| **Sampling frame** (Errington et al. 2021a) | **193 planned experiments** from **53 high-impact preclinical cancer biology papers** (published 2010–2012) | Flagship peer-reviewed journals assumed to represent mature archival standards |
| **Open data availability** (Errington et al. 2021a) | Publicly accessible for **4 of 193 experiments (2%)**; nothing shared after author requests for **131 experiments (68%)**; raw data shared for **31 (16%)**, summary data for **27 (14%)** | Severe breakdown in communal custody (`Merton 1942`) blocking basic effect-size and power checks |
| **Statistical code & reporting** (Errington et al. 2021a) | Statistical analyses reported for **78 of 193 experiments (40%)**; **1 (1%)** open code; **63 (81%)** no code shared | Analytical pipelines opaque to independent verification or forking-path inspection |
| **Protocol completeness** (Errington et al. 2021a) | **0 of 193 (0%)** included sufficient protocol detail to design a replication without author clarification; authors not at all helpful or non-responsive for **61 of 193 (32%)**, extremely or very helpful for **41%** | Tacit laboratory steps unrecorded in print; archival prose cannot regenerate physical experiments |
| **Registered Reports & execution** (Errington et al. 2021a) | **29 Registered Reports** covering **87 experiments** accepted; **76 started**, **50 experiments across 23 papers completed**; **67%** of started peer-reviewed protocols required modifications (**33%** none; **25 of 87** or **29%** across all registered experiments); **41%** of modified protocols (**21 of 87 registered**, or **24%**) completely implemented; mean duration **197 weeks** (median **181 weeks**, IQR **102–257**) | Even under dedicated funding and peer-reviewed protocols, real-world execution demands substantial adaptation and multi-year turnaround; without blinded, timestamped public deviation ledgers separating planned steps from post-seal modifications, that adaptation reopens forking paths |
| **Effect-size attenuation** (Errington et al. 2021b) | Repeating **50 of 193 planned experiments (26%)** from **23 of 53 papers** yielded **158 effects** (**136 positive, 22 null**; **117 numerical, 41 representative images**; **188 outcomes**); across **97 numerical original positive effects**, median standardized mean difference fell **85%** from **2.96** (IQR **1.71–5.70**; mean **6.15**, SD **12.39**) to **0.43** (IQR **0.15–2.06**; mean **1.37**, SD **3.01**); **94 of 97 (97%)** numerical and **108 of 118 (92%)** combined numerical and image-estimated positive effects were smaller than originals | Massive shrinkage reflecting winner's curse, collider screening, flexibility, and fragile unblinded designs |
| **Significance & rigor markers** (Errington et al. 2021b) | **42 of 97 (43%)** statistically significant in the same direction (versus **~87% expected**); **12% [3 of 25]** in animal versus **54% [39 of 72]** in non-animal experiments; **0 of 15** original animal experiments reported blinding or *a priori* sample-size calculation, **1** reported randomization | Animal preclinical literature exhibits steepest attenuation alongside absent foundational controls |
| **Multi-criterion replication** (Errington et al. 2021b) | Across five dichotomous criteria, **39 of 97 (40%)** positive effects (**21 or 22%** failing all five) and **12 of 15 (80%)** null effects succeeded on three or more criteria, combining to **51 of 112 (46%)** | Null originals replicate far more reliably than inflated positive claims; no single binary metric captures full fidelity |

Read those rows slowly without rushing to sensational conclusions. First, the failure starts **at the Archive**, long before any pipettes touch cancer cells: **zero of 193** published experiments contained enough written detail to replicate without asking the authors, and more than two-thirds yielded nothing after direct request (Errington et al. 2021a). Second, notice **epistemic fairness**: the replication authors carefully avoid concluding that every non-replicated study was fraudulent or false (Errington et al. 2021b). Biological variation, unshared tacit reagents, minor protocol modifications during a multi-year effort (averaging 197 weeks), and genuine contextual moderators can all depress replication yields. Still, the stark **divergence between animal and non-animal experiments** (12% [3 of 25] versus 54% [39 of 72] statistically significant in the same direction) coupled with **zero of 15** original animal studies reporting blinding or *a priori* sample-size calculations exposes a glaring institutional gap in basic experimental severity (Mayo 2018; Errington et al. 2021b). Third, notice the striking asymmetry on **null effects**: 12 of 15 (80%) null effects succeeded on three or more criteria compared with 39 of 97 (40%) positive effects (Errington et al. 2021b). Once a positive result survives prestige selection and unreported flexibility, it enters the literature inflated, while unglamorous nulls sit closer to reality.

Preclinical cancer biology is not an isolated outlier. Four independent research programmes already examined qualitatively and quantitatively in [Evolution, Niche Construction, and Red Queen Dynamics](14-evolution-niche-construction-and-red-queen-dynamics.md) and [Underdetermination, Partial Identification, and Severe Tests](19-underdetermination-partial-identification-and-severe-tests.md) corroborate the exact same institutional pathology across psychology and clinical medicine (without duplicating their specific numeric datasets here):

- **Protocol-to-publication outcome switching:** comparing original clinical-trial ethics protocols against published articles, Chan et al. (2004) showed systematic omission and replacement of pre-specified outcomes, heavily favoring statistically significant findings over unfavorable or null endpoints.
- **Unenforced statutory registries:** auditing legal reporting mandates on public clinical-trial registries, DeVito, Bacon, and Goldacre (2020) documented widespread non-compliance even where legislation explicitly demanded timely posting of completed trial results.
- **Slow journal correction of verified discrepancies:** tracking outcome mismatches prospectively across elite medical journals, Goldacre et al. (2019) revealed both pervasive silent outcome swapping and sluggish, inconsistent publication of correction letters when discrepancies were formally flagged.
- **Cross-field replication attenuation:** systematic multi-lab replication in psychology (Open Science Collaboration 2015) documented the same directional pattern of sharply reduced effect sizes and lower confirmation rates relative to original journal reports, alongside evolutionary incentive modeling showing why replication alone fails unless rewards shift away from raw volume (Smaldino & McElreath 2016).

Taken together, these audits demolish any comfortable myth that peer review at prestige journals suffices to verify physical reproducibility. Peer review reads a compressed narrative summary ($P\_2$) stripped of raw data, code, bench protocols, and discarded analytical paths; it cannot retrospectively reconstruct what was never preserved inside custody.

---

## 6. Designing Institutions for Severe, Reproducible Discovery

If science's fragility stems from predictable collisions among World complexity, Archive omissions, and Institutional reward markets, repair requires **structural redesign across all three planes**, not lecturing young researchers to try harder or feel more virtuous.

| Mediation Plane | Fragile Prestige-Driven Research System | Resilient Discovery & Metascience Architecture |
| :--- | :--- | :--- |
| **World ($P\_1$): Experimental & Exploratory Rigor** | Unblinded, underpowered confirmatory claims; conflating post-hoc exploration with severe testing; rigid paradigm bans killing immature ideas | Mandatory blinding, randomization, and *a priori* sizing for confirmatory claims (Errington et al. 2021b); explicit separation of labeled Feyerabendian exploration from confirmatory trials (Feyerabend 1970; Popper 1959 [1934]); Lakatosian sunset clocks exposing degenerating linguistic reinterpretation (Lakatos 1968–1969; Kitcher 1981) |
| **Archive ($P\_2$): Custody, Provenance & Adaptive Safety** | Missing raw data, private code, incomplete methods; off-registry silent pilots and covert post-seal drift; multi-paper hypothesis splitting; exhausted shared holdouts; collider-filtered null suppression | Open protocol, raw-data, and code custody before acceptance (Errington et al. 2021a; Merton 1942); Registered Reports recording unscreened denominators and exploratory pilot registries against Berkson collider bias and silent pilot laundering (Berkson 1946; Pearl 2009); blinded, timestamped public deviation ledgers separating planned steps from post-seal modifications; multiverse and specification-curve publication (Steegen et al. 2016; Simonsohn, Simmons, & Nelson 2020); cross-paper trial and analysis registry IDs preserving the true *e*-BH family denominator (Wang & Ramdas 2022); reusable holdouts pairing per-team, per-epoch privacy-budget caps with verified-entity registration quotas, a hard global epoch privacy-budget ceiling, and scheduled holdout rotation onto freshly sealed validation samples upon epoch exhaustion (Dwork et al. 2015) |
| **Institution ($P\_3$): Incentives, Norms & Independent Audit** | Hiring and grants tied to novel story count and prestige journal crests; sponsor NDA suppression of negative trials; zero penalty for non-reproducible claims; Matthew-effect insulation of senior labs | Funding independent replication arms and adversarial red-team collaborations; recognizing open datasets, validated protocols, and decisive null studies in career evaluation (Bourdieu 2004 [2001]; Daston 1995); statutory anti-suppression clauses forbidding sponsor publication veto and enforcing registry reporting laws rather than trusting voluntary pledges (DeVito, Bacon, & Goldacre 2020; Goldacre et al. 2019); severe error-statistical grading (Mayo 2018) |

Closing those adaptive loopholes requires four operational rules that block silent workarounds before publication. First, barring off-registry pilot laundering means requiring early pilot logs so failed explorations cannot vanish privately before a surviving specification is registered as confirmatory. Second, because real-world protocols legitimately shift during execution (as seen when 67% of started Registered Reports required modifications; Errington et al. 2021a), registries need blinded, timestamped public deviation ledgers that cleanly separate planned steps from post-seal changes instead of hiding drift in footnotes. Third, cross-paper trial and analysis registry identifiers must link split manuscripts back to a single parent hypothesis family so multi-paper slicing cannot deflate the true *e*-BH denominator (Wang & Ramdas 2022). Fourth, on shared evaluation holdouts, per-team, per-epoch privacy-budget caps prevent unilateral starvation by a single team, whereas blocking colluding groups or sockpuppet (Sybil) accounts from pooling separate budgets requires verified-entity registration quotas, a hard global epoch privacy-budget ceiling across pooled queries, and scheduled holdout rotation onto freshly sealed validation samples when the epoch ceiling is exhausted (since $k$ colluding identities spending budget $\varepsilon\_0$ each pool aggregate leakage $k\varepsilon\_0$ under basic additive composition of differential privacy; Dwork et al. 2015). These holdout safeguards pair with statutory anti-suppression clauses forbidding sponsors from vetoing publication of negative or inconvenient trials.

One governance safeguard prevents metascience itself from degenerating into bureaucratic theater. As Daston (1995) reminds us, **every reform metric becomes a new sieve**. Turn replication rates, open-data badges, or Registered Report counts into blunt quantitative scorecards tied directly to university budgets, and institutions immediately learn to pad badges with trivial replications, dump unannotated junk files into repositories, or avoid risky genuinely novel questions in favor of guaranteed tiny confirmations.

Stochology evaluates finished research programmes through the **strictly *ex-post* co-diagnostic pair** $\mathcal{D}\_{\mathrm{diag}} = \bigl(M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}}\bigr)$, pairing the non-substitutable minimum across epistemic severity ($S\_{\mathrm{epi}}$), experimental/resource durability ($S\_{\mathrm{vital}}$), and institutional accountability ($S\_{\mathrm{gov}}$) with external harm or distortion displaced outside the laboratory ($\Theta\_{\mathrm{basin}}$), such as misleading downstream clinicians, patients, or public regulators. **The minimum is not a weighted sum.** Dazzling statistical elegance cannot rescue unblinded, unshared animal protocols; spotless open-data custody cannot turn a degenerating, unfalsifiable vocabulary into live science; and neither *ex-post* verdict may ever operate as a mechanical formula killing bold, explicitly labeled counter-inductive exploration before instruments mature (Feyerabend 1970). Discovery advances when boldness and severe scrutiny share one house without ever confusing an unverified conjecture for a settled fact.

---

## Formal Note

This note derives three exact analytical results supporting Sections 3 and 4, linking directly to [Appendix A](appendix-a-mathematics.md) and [Appendix E](appendix-e-lexicon.md). Symbol disambiguations are fixed strictly here: $\alpha\_{\mathrm{test}} \in (0, 1)$ denotes per-test Type I error probability (separate from Pareto tail exponent $\alpha$); $\beta\_{\mathrm{err}} \in (0, 1)$ denotes Type II error probability (power $1 - \beta\_{\mathrm{err}}$); $R\_{\mathrm{prior}} > 0$ denotes pre-study odds of true-to-null hypotheses (separate from vital reserves $R$, selection indicator $R$, reproduction number $R\_0$, and ethical refusals $R\_1$–$R\_3$); $u \in [0, 1)$ denotes Ioannidis's bias share converting otherwise non-positive probed findings into reported positives; and $\theta, \gamma\_X, \gamma\_Y$ denote linear structural coefficients in the causal DAG equations matching Figure 1. No parameters are instantiated numerically.

### 1. Researcher-Degrees-of-Freedom Multiple-Testing Inflation

Consider $m \ge 1$ null hypotheses tested independently, each at nominal false-positive rate $\alpha\_{\mathrm{test}} \in (0, 1)$. The **family-wise error rate** (probability of at least one false positive across all $m$ tests) equals:

$$\mathrm{FWER}(m) = 1 - (1 - \alpha\_{\mathrm{test}})^m.$$

Three properties govern branching analytical exploration (Gelman & Loken 2014):

1. **Strict monotone growth toward certainty:** the marginal jump from test $m$ to $m + 1$ is $\mathrm{FWER}(m + 1) - \mathrm{FWER}(m) = \alpha\_{\mathrm{test}}(1 - \alpha\_{\mathrm{test}})^m > 0$, with $\lim\_{m \to \infty} \mathrm{FWER}(m) = 1$. Using the elementary inequality $1 - \alpha\_{\mathrm{test}} \le \exp(-\alpha\_{\mathrm{test}})$ alongside the union bound gives the exact sandwich:
   $$1 - \exp(-m\alpha\_{\mathrm{test}}) \le \mathrm{FWER}(m) \le \min(1,\\; m\alpha\_{\mathrm{test}}).$$
2. **Combinatorial forking paths:** when an analyst confronts $k$ independent binary modeling choices (inclusion rules, transforms, covariates, stopping points), the pipeline space spans $m = 2^k$ distinct tests. Reaching a specified false-positive chance $\pi^\ast \in (0, 1)$ under independent nulls requires only $\lceil m^\ast \rceil$ tests, where $m^\ast = \frac{\ln(1 - \pi^\ast)}{\ln(1 - \alpha\_{\mathrm{test}})}$.
3. **Worst-case arbitrary-dependence control (Bonferroni bound):** let $A\_1, \dots, A\_m$ denote false-positive events across $m$ tests with *any* dependence structure, including correlated specification curves or adaptively chosen forks. Setting per-test threshold $\alpha\_{\mathrm{Bonf}} := \alpha\_{\mathrm{test}} / m$ yields, by subadditivity:
   $$\mathbb{P}\\!\left(\bigcup\_{j=1}^{m} A\_j\right) \le \sum\_{j=1}^{m} \mathbb{P}(A\_j) = m \cdot \frac{\alpha\_{\mathrm{test}}}{m} = \alpha\_{\mathrm{test}}.$$

*(Boundary caveat:* real data-dependent forking paths are correlated and adaptive rather than independent, so $1 - (1 - \alpha\_{\mathrm{test}})^m$ serves as the independent benchmark rather than an exact count of correlated choices. Bonferroni protects family-wise error conservatively against arbitrary dependence, while large correlated specification families or adaptive holdout reuse call for *e*-BH control (Wang & Ramdas 2022) or differentially private reusable holdouts (Dwork et al. 2015).)

### 2. Ioannidis Post-Study Positive Predictive Value (`PPV`) Sensitivity

Following Ioannidis (2005), suppose a scientific domain probes a pool of candidate relationships of which pre-study odds of true to null equal $R\_{\mathrm{prior}} > 0$ (so fraction $\frac{R\_{\mathrm{prior}}}{R\_{\mathrm{prior}} + 1}$ are true and $\frac{1}{R\_{\mathrm{prior}} + 1}$ are null). Apply a test with Type I error $\alpha\_{\mathrm{test}} \in (0, 1)$, Type II error $\beta\_{\mathrm{err}} \in (0, 1)$ (power $1 - \beta\_{\mathrm{err}}$), and bias share $u \in [0, 1)$ representing the proportion of otherwise negative probed relationships pushed into reported positive claims by flexible design, selective reporting, or vested pressure.

Normalized to total pool size, true reported positives equal $\frac{R\_{\mathrm{prior}}}{R\_{\mathrm{prior}} + 1}\bigl(1 - \beta\_{\mathrm{err}} + u\beta\_{\mathrm{err}}\bigr)$ and false reported positives equal $\frac{1}{R\_{\mathrm{prior}} + 1}\bigl(\alpha\_{\mathrm{test}} + u(1 - \alpha\_{\mathrm{test}})\bigr)$. Taking the posterior share of true discoveries yields Ioannidis's (2005) exact identity:

$$\mathrm{PPV}(R\_{\mathrm{prior}}, \alpha\_{\mathrm{test}}, \beta\_{\mathrm{err}}, u) = \frac{R\_{\mathrm{prior}}(1 - \beta\_{\mathrm{err}} + u\beta\_{\mathrm{err}})}{R\_{\mathrm{prior}} + \alpha\_{\mathrm{test}} - \beta\_{\mathrm{err}} R\_{\mathrm{prior}} + u - u\alpha\_{\mathrm{test}} + u\beta\_{\mathrm{err}} R\_{\mathrm{prior}}}.$$

Let $D := R\_{\mathrm{prior}}(1 - \beta\_{\mathrm{err}} + u\beta\_{\mathrm{err}}) + \alpha\_{\mathrm{test}} + u(1 - \alpha\_{\mathrm{test}}) > 0$ denote the denominator. Exact partial derivatives verify directional sensitivity cleanly:

$$\frac{\partial \mathrm{PPV}}{\partial R\_{\mathrm{prior}}} = \frac{\bigl(\alpha\_{\mathrm{test}} + u(1 - \alpha\_{\mathrm{test}})\bigr)(1 - \beta\_{\mathrm{err}} + u\beta\_{\mathrm{err}})}{D^2} > 0,$$

$$\frac{\partial \mathrm{PPV}}{\partial u} = \frac{-R\_{\mathrm{prior}}\bigl((1 - \beta\_{\mathrm{err}}) - \alpha\_{\mathrm{test}}\bigr)}{D^2}.$$

Thus `PPV` increases strictly with pre-study odds $R\_{\mathrm{prior}}$ everywhere, and **decreases strictly with bias $u$** whenever the test is informative ($1 - \beta\_{\mathrm{err}} > \alpha\_{\mathrm{test}}$; power exceeds false-positive rate). Solving $\mathrm{PPV} > 1/2$ gives the exact **truth-majority threshold** on prior odds:

$$\mathrm{PPV} > \frac{1}{2} \iff R\_{\mathrm{prior}} > R\_{\mathrm{prior}}^\ast := \frac{\alpha\_{\mathrm{test}} + u(1 - \alpha\_{\mathrm{test}})}{1 - \beta\_{\mathrm{err}} + u\beta\_{\mathrm{err}}}.$$

At zero bias ($u = 0$), $R\_{\mathrm{prior}}^\ast = \alpha\_{\mathrm{test}} / (1 - \beta\_{\mathrm{err}})$, recovering the classic unbiased likelihood ratio. As bias approaches saturation ($u \to 1^-$), $\lim\_{u \to 1^-} R\_{\mathrm{prior}}^\ast = 1$: no nominal threshold or sample size can keep published claims mostly true once pervasive flexibility overwhelms tests in low-prior arenas ($R\_{\mathrm{prior}} < 1$). Connecting Section 3's warning on competing teams directly to this identity, suppose $n \ge 1$ independent teams test the same hypothesis at nominal rate $\alpha\_{\mathrm{test}}$ and only a positive result reaches print: under the null, the effective false-positive rate expands to $\alpha\_{\mathrm{eff}} = 1 - (1 - \alpha\_{\mathrm{test}})^n$. Substituting $\alpha\_{\mathrm{eff}}$ for $\alpha\_{\mathrm{test}}$ (at fixed $\beta\_{\mathrm{err}}$) strictly elevates $R\_{\mathrm{prior}}^\ast$ for all $u \in [0, 1)$ because $\partial R\_{\mathrm{prior}}^\ast / \partial \alpha\_{\mathrm{eff}} = (1 - u)/(1 - \beta\_{\mathrm{err}} + u\beta\_{\mathrm{err}}) > 0$; even when independent teams also raise combined discovery probability to $1 - \beta\_{\mathrm{err}}^n$ (as in the multiple-team formulation of Ioannidis 2005), letting $n \to \infty$ sends both $\alpha\_{\mathrm{eff}} \to 1$ and $\beta\_{\mathrm{err}}^n \to 0$, forcing $\lim\_{n \to \infty} R\_{\mathrm{prior}}^\ast = 1$ (while small-$n$ shifts can be non-monotone when $u > 0$). *(Methodological limit:* per Goodman & Greenland 2007, $u$ and $R\_{\mathrm{prior}}$ vary strongly across fields and study designs; this equation maps local sensitivity rather than stamping one uniform failure rate on all research.)

### 3. Confounder Versus Berkson Collider Selection Sign-Reversal (Figure 1)

Accompanying Figure 1, contrast the two three-node linear-Gaussian structures (Pearl 2009), where all exogenous noise terms are mutually independent with zero mean and positive variances ($\sigma\_X^2, \sigma\_Y^2, \sigma\_C^2, \sigma\_\eta^2 > 0$, and $\sigma\_B^2 \ge 0$):

1. **Confounder ($X \leftarrow C \to Y$):** let $X = \alpha\_X C + \varepsilon\_X$ and $Y = \alpha\_Y C + \varepsilon\_Y$ ($\alpha\_X, \alpha\_Y \neq 0$). Unconditionally, $\mathrm{Cov}(X, Y) = \alpha\_X \alpha\_Y \sigma\_C^2 \neq 0$ (spurious association). Conditioning on $C$ removes the common cause identically via Schur complement: $\mathrm{Cov}(X, Y \mid C) = 0$.
2. **Berkson collider ($X \to B \leftarrow Y$, null true link):** let $X$ and $Y$ be independent ($\mathrm{Cov}(X, Y) = 0$) and jointly drive selection score $B = \gamma\_X X + \gamma\_Y Y + \varepsilon\_B$ with $\gamma\_X, \gamma\_Y > 0$. Conditioning on $B$ (filtering on published, funded, or hospitalized cases) induces a **strictly negative** conditional covariance and correlation:
   $$\mathrm{Cov}(X, Y \mid B) = -\frac{\gamma\_X \gamma\_Y \sigma\_X^2 \sigma\_Y^2}{\gamma\_X^2 \sigma\_X^2 + \gamma\_Y^2 \sigma\_Y^2 + \sigma\_B^2} < 0,$$
   $$\mathrm{Corr}(X, Y \mid B) = -\frac{\gamma\_X \gamma\_Y \sigma\_X \sigma\_Y}{\sqrt{(\gamma\_Y^2 \sigma\_Y^2 + \sigma\_B^2)(\gamma\_X^2 \sigma\_X^2 + \sigma\_B^2)}} < 0.$$
3. **Sign-reversal theorem (positive true effect flipped negative):** suppose $X$ genuinely *causes* $Y$ positively ($Y = \theta X + \eta$ with $\theta > 0$, $\eta \perp X$, $\mathrm{Var}(\eta) = \sigma\_\eta^2 > 0$), while both feed the selection gate $B = \gamma\_X X + \gamma\_Y Y + \varepsilon\_B = (\gamma\_X + \gamma\_Y \theta) X + \gamma\_Y \eta + \varepsilon\_B$ ($\gamma\_X, \gamma\_Y > 0$). Computing the exact Gaussian conditional covariance gives:
   $$\mathrm{Cov}(X, Y \mid B) = \frac{\sigma\_X^2\bigl(\theta \sigma\_B^2 - \gamma\_X \gamma\_Y \sigma\_\eta^2\bigr)}{(\gamma\_X + \gamma\_Y \theta)^2 \sigma\_X^2 + \gamma\_Y^2 \sigma\_\eta^2 + \sigma\_B^2}.$$
   Therefore, conditioning on the collider $B$ **reverses the true positive relationship into a negative observed correlation** ($\mathrm{Cov}(X, Y \mid B) < 0$) if and only if:
   $$\theta \sigma\_B^2 < \gamma\_X \gamma\_Y \sigma\_\eta^2.$$
   In particular, as gate selection tightens ($\sigma\_B^2 \to 0$), sign reversal occurs for *every* finite positive causal effect $\theta > 0$ whenever unexplained outcome variance $\sigma\_\eta^2$ remains positive.
4. **Binary OR-gate case (Berkson 1946):** for independent binary traits $X \sim \mathrm{Bernoulli}(p\_X)$ and $Y \sim \mathrm{Bernoulli}(p\_Y)$ ($p\_X, p\_Y \in (0, 1)$) entering a cohort whenever $B = \mathbf{1}\lbrace X = 1 \text{ or } Y = 1 \rbrace = 1$, conditioning on $B = 1$ yields $\mathbb{P}(Y = 1 \mid X = 0, B = 1) = 1$ versus $\mathbb{P}(Y = 1 \mid X = 1, B = 1) = p\_Y$, producing an exact negative association jump $\mathbb{P}(Y = 1 \mid X = 1, B = 1) - \mathbb{P}(Y = 1 \mid X = 0, B = 1) = -(1 - p\_Y) < 0$ despite total population independence.

*(Domain boundary:* Gaussian conditional covariance formulas hold exactly under multivariate normality and characterize linear partial regression generally; under nonlinear threshold gates such as journal acceptance cutoffs, the sign-reversal direction persists qualitatively, though exact magnitudes depend on tail shape.)

---

## Bridge

Examining science and metascience exposes how fragile the Archive becomes whenever career incentives reward dramatic positive surprises, analytical pipelines remain hidden behind missing code and incomplete methods, and selective publication gates act as Berkson colliders skewing our view of reality. Nowhere do those epistemic defects extract a steeper human price than at the bedside and inside public-health emergencies, where diagnostic tests, unblinded preclinical promises, scarce hospital beds, and rapidly mutating pathogens collide with irreversible biological clocks. [Medicine, Epidemics, and Triage Under Irreversible Clocks](43-medicine-epidemics-and-triage-under-irreversible-clocks.md) enters the clinic and the epidemic curve, showing how exponential transmission, presymptomatic spread, unrepresentative genomic databases, and tragic allocation choices test every safeguard when hesitation costs lives measured in hours.
