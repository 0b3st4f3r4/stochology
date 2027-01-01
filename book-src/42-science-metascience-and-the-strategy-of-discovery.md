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

Two prestige moments occur inside the same lab world. In the first, a celebrated cancer-biology paper racks up hundreds of citations after announcing a bold tumor-shrinking mechanism in a flagship journal. An independent team then tries to rerun the exact test, only to find missing raw data, missing code, and methods that skip vital bench steps (Errington et al. 2021a).

In the second, a data team tunes a model across dozens of prep variants on a shared benchmark until one run clears a famous cutoff. They sincerely believe they found real signal. They never see that reusing the same holdout quietly drained the test of statistical validity (Gelman & Loken 2014; Dwork et al. 2015).

Neither story needs a villain cooking spreadsheets in a basement. Both happen on cue when **science** plays three roles at once: testing real nature on $P\_1$, storing raw data, code, and steps in an archive on $P\_2$, and handing out prizes, tenure, grants, and cash on $P\_3$. [Industrial Supply Chains, Logistics, and High-Hazard Infrastructure](41-industrial-supply-chains-logistics-and-high-hazard-infrastructure.md) showed how paper comfort splits from steel and pressure. Now Stochology points the same lens at **science itself**.

Metascience is not cynicism. It defends the one craft built to catch our favorite lies before they hit patients, laws, or bridges. Three questions drive us. How should philosophy of science guide a *strategy* of inquiry that stays strict without killing bold young ideas? How do prestige, forking paths, filters, and Berkson colliders bend the published record? And what rules bring back honest replication without choking discovery?

---

## 1. Demarcation, Paradigms, and the Strategy of Discovery

Put those two lab stories on a seminar table with five famous thinkers. Watch them talk right past each other over one missing clock.

**Karl Popper** strikes first with **falsifiability** (Popper 1959 [1934]). Claims earn the name "science" not from rosy confirmations, which bendy stories mint on demand. They earn it by sticking their necks out where nature can prove them wrong. **Thomas Kuhn** fires back from the lab bench (Kuhn 1962). Real physicists do not torch a fertile **paradigm** over one weird assay. They run **normal science** inside shared tools until stubborn flaws force a crisis and a **paradigm shift**.

### Ludwik Fleck and the Collective Roots of Paradigms

Before the debate heats up, step one generation behind Kuhn to a working microbiologist who watched ideas harden on real blood plates. In an early medical essay, **Ludwik Fleck** threw out static textbook essences (Fleck 1927). Illness, he wrote, is a singular, moving, irreversible path under patchy clues and real biological clocks. Eight years later, in *Genesis and Development of a Scientific Fact*, Fleck traced the Wassermann syphilis test across **proto-ideas**, *Präideen*, **thought styles**, *Denkstil*, and **thought collectives**, *Denkkollektiv* (Fleck 1935/1979). A thought style primes perception before data hit the table, picking which flaws count as real puzzles.

Inside a closed group, **thought coercion**, *Denkzwang*, and a **harmony of illusions**, *Harmonie der Täuschungen*, mesh habits, tools, and stories so smoothly that custom feels like bare nature without fraud. Fleck paired **active connections**, the choices built by the group, with **passive connections**, the pushback felt as resisting revision. In that 1935 monograph, both stay braided inside the thought style (Fleck 1935/1979), while Stochology adds physical absorbing barriers on World ($P\_1$) and hard Type III misspecification floors as its own layer.

Fleck also mapped two social tiers: an inner **esoteric circle** of specialists and a wider **exoteric circle** of users and publics. Beside them sit two kinds of print: rough, conflict-bearing **journal science**, *Zeitschriftenwissenschaft*, and smoothed **handbook science**, *Handbuchwissenschaft*. Talk only inside one ring, and dogma turns to stone, whereas **intercollective traffic** cracks it open.

Now pull **Imre Lakatos** back to the table (Lakatos 1968–1969; 1970; 1971). Kuhn asks why scientists live with anomalies, and Lakatos asks how long that patience stays rational and what a programme must discover to earn more of it (Kuhn 1962; Lakatos 1970; 1971). He audits **research programmes** over time, where a **negative heuristic** shields a **hard core** while a **protective belt** of helpers takes the shocks.

Shielding stays legitimate only while revisions turn **theoretically progressive** by predicting novel facts and **empirically progressive** by confirming some. Otherwise, tweaks slide into what Lakatos called "content-decreasing (linguistic) reinterpretation," growing busier as real risk shrinks (Lakatos 1968–1969). Philip Kitcher aimed the same barb at unification: loosen fill-in rules, and fancy terms sit "idling," claiming to explain all while constraining zero derivations (Kitcher 1981).

Then **Paul Feyerabend**, Lakatos's best friend and sharpest thorn, leans back and grins (Feyerabend 1970; 1975; 1978). Rigid scorecards shoot bold young ideas before their tools grow up. **Counter-induction** works because fresh rivals clash with old gauges long before they win on points. Yet skip sunset clocks and outside custody, and pluralism turns into a free pass for decay. So smart discovery splits its portfolio: tight Kuhn–Lakatos rigor for high-prior normal science, beside a fenced, clearly labeled Feyerabend lane that earns policy or bedside weight *only* after outside proof.

For this comparison, picture an idealized seminar room with three walls removed: endless time, equal academic stakes, and an uncaptured Archive. Stochology flips that baseline. That calm room is the zero-friction special case. The general case is rushed, irreversible, uneven inquiry across World on $P\_1$, Archive on $P\_2$, and Institution on $P\_3$.

### Four Non-Commuting Valves Under Vital-Clock Preemption

Picture one live claim passing through this chapter's vital brake and four discovery valves ($B\_1$ and $V\_1$–$V\_4$), which govern how scientific claims survive testing. Do not confuse this sequence with [Chapter 57](57-the-sealed-bow-and-the-uncommuted-verdict.md)'s five-stage ordered acceptance predicate, which sequences action checks; they are different sequences, not two counts of the same thing. **Change the order, and the verdict flips:**

| Station | Philosophical Lineage & Axis | Typed Job at the Bench | Failure If Reordered or Unbounded |
| :--- | :--- | :--- | :--- |
| **Brake $B\_1$** | Physical irreversibility & *kairós* (`T5`, $P\_1$) | Checks whether response finishes strictly inside a certified lower survival bound; otherwise halts and releases only defensive buffers | Historical patience arrives after absorbing ruin |
| **Valve $V\_1$** | Feyerabend (1970; 1975; 1978) & Fleck intercollective circulation (`T1`, $P\_3 \to P\_2$) | Cracks closed frames before sealing through outsider and exoteric challenge | Closed vaults preserve omissions; unbounded pluralism excuses evasion |
| **Valve $V\_2$** | Fleck (1935/1979), Kuhn (1962), & da Costa/Belnap (`T3`, $P\_2$) | Holds live journal-science conflicts ($\mathbf{b}$) and gaps ($\mathbf{n}$) in quarantine while rejecting false-only records ($\mathbf{f}$) | Premature handbook smoothing erases dissent; raw conflict triggers physical action |
| **Valve $V\_3$** | Lakatos (1968–1969; 1970; 1971) (`T2`, $P\_2 \to P\_1$) | Caps auxiliary rescue patches against an independent, pre-anomaly budget inherited across corporate shells | Infinite historical alibis or rebranding resets shield degenerating programmes |
| **Valve $V\_4$** | Popper (1959 [1934]), Mayo (1996; 2018), & Spanos (2021) (`T2`, $P\_2 \to P\_1$) | Runs severe statistical tests adjusted for repeated checks and verified assumptions | Naive binary falsification kills fertile young ideas; peeking inflates false alarms |

**Swap the valves and watch the lab break.** Suppose a claim clears the stats test at $V\_4$, yet you jump $V\_4$ to the front. Skip $B\_1$, and the test cheers while the survival clock hits zero. Skip $V\_1$, and it blesses a closed room that locked half the public out. Skip $V\_2$, and it deletes a live clash ($\mathbf{b}$) for neatness. Skip $V\_3$, and it waves through a theory past its patch cap. Those four schools are not rivals erasing one another. They are **typed, non-commuting valves** chained behind the vital clock.

Can Valve $V\_3$ automate every judgment? Not quite. Lakatos sorted rescue moves into three types (Lakatos 1970, pp. 175–176 n. 2–3; 1971). *Ad hoc*₁ adds zero novel content, while *ad hoc*₂ adds unconfirmed novel content separated from fresh pre-registered bets by sunset rules in [Reflexive Brakes and the Five Canonical Falsifiers](38-reflexive-brakes-and-the-five-canonical-falsifiers.md), and *ad hoc*₃ adds confirmed excess cut loose from the guiding plan.

Freezing an independent patch cap before the first anomaly, inherited across spin-offs, sales, and renames so shell games cannot wipe the tally, caps *ad hoc*₁ and *ad hoc*₂ moves cleanly. Judgment on *ad hoc*₃ remains irreducibly human.

### Post-1975 Extensions and the Three Stochological Brakes

Philosophy of science did not freeze in 1975. Four newer waves sharpened parts of the bench:

- **Formal structures and quasi-truth:** structuralist theory maps, partial structures and quasi-truth, and problem-solving traditions (Sneed 1971; Balzer, Moulines, & Sneed 1987; da Costa & French 2003; Laudan 1977).
- **Error stats and virtue limits:** severe tests and statistical fit, plus an Arrow-style impossibility over Kuhn's five virtues (Mayo 1996; 2018; Spanos 2021; Kuhn 1977; Okasha 2011).
- **Social checks, values, and urgency:** transformative critique, inductive risk, post-normal science, and epistemic iteration (Longino 1990; 2002; Rudner 1953; Douglas 2000; 2009; Funtowicz & Ravetz 1993; Chang 2004; 2022).
- **Network effects:** honest over-connected lock-in versus active propaganda (Zollman 2007; 2010; O'Connor & Weatherall 2019).

Yet three blind spots still crack those models outside quiet seminars:

1. **Irreversible time on $P\_1$:** Lakatos admits there is "no instant rationality" (Lakatos 1970; 1971), yet patience fails whenever absorbing ruin arrives before historians can grade the programme. Timely action requires a certified lower survival bound, separate from the upper bound governing ruin ahead of retrospective appraisal ([Reflexive Brakes and the Five Canonical Falsifiers](38-reflexive-brakes-and-the-five-canonical-falsifiers.md)).
2. **Uneven stakes on $P\_3$:** The calm idealization assumes institutional losses match those of affected people and every voice carries equal weight. Real firms combine limited liability, delay profits, and status discounting to turn scholarly caution into stall tactics.
3. **Pre-seal archive capture on $P\_2$:** Timeless confirmation trusts received rows and misses scope trimming *before* the seal, when honest and hacked files look identical inside custody.

Take those three traps seriously, and Stochology stands as a proposed **self-limiting formal-empirical science** keeping three lanes apart: its deductive math core, its empirical hypotheses (Collapse Propositions 1–3 and the five canonical falsifiers $F\_1$–$F\_5$), and its declared ethical bounds (Douglas 2000; 2009; Feyerabend 1978). The 280-configuration index in [Appendix B](appendix-b-architecture-verification.md) remains a purely structural atlas.

Neither Collapse Propositions 1–3 nor the five canonical falsifiers ($F\_1$–$F\_5$) carry empirical corroboration today, so none may be cited as an established empirical warrant or a live regulatory cut-off yet. The full custody, completion, and horizon conditions for ending that suspension, together with the valve-ordering, multiplicity, clock, and latch rules, live in **Formal Note §4** and [Reflexive Brakes and the Five Canonical Falsifiers](38-reflexive-brakes-and-the-five-canonical-falsifiers.md) (Formal Note §6).

---

## 2. The Moral Economy and Sociology of Scientific Fields

Rules on paper never enforce themselves, because living communities uphold or erode them. Robert K. Merton named four classic norms of science, remembered as **CUDOS** (Merton 1942):

1. **Communalism, or communism in Merton's phrase:** Results belong in the open archive, not secret vaults, because hidden proofs cannot be checked.
2. **Universalism:** Claims rise or fall on evidence, never on rank, flag, crest, or status.
3. **Disinterestedness:** Rewards track getting nature right, not pleasing a sponsor or nursing an ego.
4. **Organized skepticism:** Every claim faces structured critique and repeat tests before it turns into textbook fact.

Keep the two Mertons apart: **R. K. Merton** owns these norms, separate from portfolio theory (Merton 1942). As he later noted with the **Matthew effect**, real labs break universalism daily (Merton 1968). Famous names and rich departments draw extra credit, grants, and warm reviews over lesser-known peers who arrived first.

Pierre Bourdieu mapped science as a tough **field** ruled by **symbolic capital** (Bourdieu 2004 [2001]). Labs race for priority, citations, top journals, and grants. He refused both starry idealism and crude relativism. Science stays free *only* when rivals must beat each other using shared gear, open logs, and public tests. Let prestige bypass cross-checks, and symbolic capital eats truth alive.

Lorraine Daston found a quieter rub in the **moral economy of science**: how distant strangers decide whom to trust (Daston 1995). Counting, she warned, "is necessarily a sieve." It drops local texture so numbers travel fast. Chase "the cults of communicability and impartiality [again,] with or without accuracy," and clean dashboards win committees while real facts fall through the mesh (Daston 1995).

Remember the cultural-selection trap from [Evolution, Niche Construction, and Red Queen Dynamics](14-evolution-niche-construction-and-red-queen-dynamics.md) and [Underdetermination, Partial Identification, and Severe Tests](19-underdetermination-partial-identification-and-severe-tests.md)? Paul Smaldino and Richard McElreath showed how rewarding raw paper volume drives rigor down and false findings up, even when peers try to replicate (Smaldino & McElreath 2016). Read Merton, Bourdieu, and Daston together, and one blunt law emerges (Merton 1942; 1968; Bourdieu 2004 [2001]; Daston 1995). **Pay for flashy stories over solid archives, and organized skepticism stops paying rent.**

---

## 3. Forking Paths, Adaptive Reuse, and Error-Statistical Discipline

Assume zero fraud. Data-rich labs still drown in **hidden wiggle room**, which Andrew Gelman and Eric Loken dubbed the **"garden of forking paths"** (Gelman & Loken 2014). Between raw rows and the final *p*-value sit dozens of fair forks: trims, covariates, transforms, subgroups, stops, and outcomes. Pick your fork *after* peeking, and one printed test still hides a whole branching tree.

Fork a pipeline across $k$ free binary choices and you create $2^k$ distinct paths; under independent nulls that drives false alarms toward certainty, though strong dependence across forks does not force false-positive probability near 1 (Gelman & Loken 2014). **Adaptive reuse** wrecks holdout splits even with fixed rules: Cynthia Dwork and colleagues showed how repeated peeks leak the test set into tuning, and built the **reusable holdout** guarded by differential-privacy noise (Dwork et al. 2015).

Three shields block that drift:

1. **Multiverse and specification curves:** Sara Steegen and colleagues lay out the whole analytical **multiverse** instead of hiding behind one favorite choice (Steegen et al. 2016). Uri Simonsohn, Joseph Simmons, and Leif Nelson rank all runs on a **specification curve** and test them jointly against a correlated null (Simonsohn, Simmons, & Nelson 2020).
2. **Severe testing:** Deborah Mayo ties trust to **severity** (Mayo 1996; 2018). Passing counts only if the data fit the claim and the test would probably have flagged a specified discrepancy of relevant size had the claim been false by that margin (Mayo 2018). Sloppy probes prove nothing. Forked searches let noise pass too easily.
3. **Arbitrary-dependence *e*-values:** Correlated curves break classic *p*-value bounds. Ruodu Wang and Aaditya Ramdas built ***e*-BH** to cap false-discovery rates under **any dependence**, provided the *e*-values are valid at the stopping times actually used and cross-paper IDs keep the full test family together (Wang & Ramdas 2022).

What does all this slippage do to the published record? John Ioannidis ran Bayes' rule on it (Ioannidis 2005). A positive claim's **positive predictive value**, `PPV` (the probability a positive finding is a true positive under the model), turns jointly on **pre-study odds** $R\_{\mathrm{prior}}$, power, rival teams testing the same hunch, and **bias** $u$ pushing misses into hits. Low priors, tiny samples, and creeping bias can sink nominal significance fast.

Still, do not swing too far into cynicism. Steven Goodman and Sander Greenland hit back hard against blanket doubt (Goodman & Greenland 2007). Slapping one bleak bias number on every field blurs tight randomized trials with messy fishing trips. Treat Ioannidis's formula as a **sensitivity map**, not a doom slogan (Ioannidis 2005). It shows *how fast* `PPV` sinks when bias $u$ climbs (for an informative test whose power exceeds its false-positive rate) or prior odds $R\_{\mathrm{prior}}$ fall below break-even.

---

## 4. When Gatekeeping Bends the Evidence: Confounders and Berkson Colliders

Even flawless pre-registration and spotless statistical code fail when *institutional screening itself* warps the sample entering print. Scientists recognize confounding instinctively, yet routinely miss its twin geometric trap: **collider selection bias**, spotted in hospital tables by Joseph Berkson and mapped inside causal graphs by Judea Pearl (Berkson 1946; Pearl 2009).

![Confounder and Berkson collider causal DAGs](figures/fig-03-causal-dags.svg)

*Figure 1: Confounder (common cause, left) versus Berkson collider (common effect, right). Conditioning on a confounder $C$ blocks a spurious back-door path between $X$ and $Y$; conditioning on a collider $B$ opens a spurious association where none existed and can reverse even a genuine positive relationship.*

Read Figure 1 straight against scientific gatekeeping:

- **The Confounder ($X \leftarrow C \to Y$, left panel):** Rich labs $C$ buy slick software $X$ and turn out cleaner protocols $Y$. Compare users against non-users, and you mix software skill with money, reagents, and staff. Condition on $C$, and the fake link vanishes (Pearl 2009).
- **The Berkson Collider ($X \to B \leftarrow Y$, right panel):** Flip the arrows. **Journal acceptance, grant awards, or review picks**, labeled $B$, reward *either* flashy novelty $X$ *or* solid rigor $Y$, or their sum. Across all drafts, novelty and rigor may sit unrelated or even rise together. **Filter down to published papers at $B = 1$, and you conditioned on a common effect!** A dull paper needed huge rigor to pass, while a wild surprise slid through on thin blinding or tiny samples. Inside print, careful work looks boring and bold claims look sloppy. Pure gatekeeping built that illusion (Berkson 1946; Pearl 2009).

Tighten a selective gate around a single slice of score, and even two traits that genuinely rise together can flip to a negative correlation inside the published archive. Simple cutoff thresholds behave differently and do not always force that flip, so **Formal Note §3** separates exact-slice conditioning from threshold truncation. What does that wreck outside the lab?

- Hunt drug targets only in flagship journals, and you pick extreme effect sizes bound to shrink on retest (Ioannidis 2005; Errington et al. 2021b).
- Study "winning traits" only among funded firms or prize shortlists. Caution and boldness look like enemies, even when they rise together across the full pool.
- Judge error rates only after a public scandal, and you filter on loud extremes. Without the **full unscreened denominator**, base rates lie.

In honest archival work, **the rejected pile is gold**. Registered Reports and open null logs reduce selection and collider bias substantially by logging tests *before* results open or slam the journal door, though attrition, protocol departures, and off-registry pilots can still leave residual bias.

---

## 5. Anatomy of the Replication Crisis: Preclinical Cancer Biology and Trial Reporting

Talk of colliders sounds abstract until you stare at a real replication audit. The **Reproducibility Project: Cancer Biology** measured the gap between glossy journals on $P\_2$ and real lab benches on $P\_1$ across two landmark *eLife* reports (Errington et al. 2021a; Errington et al. 2021b).

Start with **whether labs could even repeat the setup**, logged in *eLife* 10, e67995 (Errington et al. 2021a):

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

Take those rows slow. First, failure hits **at the Archive**, before a single pipette moves. **Zero of 193** published tests gave enough detail to rerun without calling the authors. Over two-thirds shared nothing after direct asks (Errington et al. 2021a).

Second, stay fair: the authors never claimed every missed rerun proved fraud (Errington et al. 2021b). Living cells drift, unwritten bench tricks matter, and multi-year runs averaging 197 weeks demand real tweaks. Still, look at the gap between animal and non-animal work: 12% [3 of 25] versus 54% [39 of 72] significant in the same direction. Pair that with **zero of 15** original animal studies reporting blinding or *a priori* sizing, and a stark rigor hole jumps off the page (Mayo 2018; Errington et al. 2021b).

Third, compare **null effects** against positives. On three or more criteria, 12 of 15 nulls replicated, or 80%, against just 39 of 97 positive claims, or 40% (Errington et al. 2021b). Flashy positives enter print inflated by screening and wiggle room, while plain nulls sit closer to earth.

Is cancer biology an odd outlier? No. Four audits from [Evolution, Niche Construction, and Red Queen Dynamics](14-evolution-niche-construction-and-red-queen-dynamics.md) and [Underdetermination, Partial Identification, and Severe Tests](19-underdetermination-partial-identification-and-severe-tests.md) hit the same nerve, omitting their raw datasets here:

- **Outcome swapping:** An-Wen Chan and colleagues checked trial ethics files against published papers. Unfavorable or null endpoints quietly vanished, while lucky significant ones stepped up (Chan et al. 2004).
- **Ignored registry laws:** Nicholas DeVito, Seb Bacon, and Ben Goldacre audited public trial registries. Widespread non-compliance persisted even where laws mandated posting on time (DeVito, Bacon, & Goldacre 2020).
- **Sluggish fixes:** Ben Goldacre and colleagues tracked live outcome swaps across top medical journals. Silent switches ran rampant, and correction letters crawled out late or never (Goldacre et al. 2019).
- **Cross-field shrinkage:** Multi-lab reruns in psychology saw sharp drops in effect size and confirmation (Open Science Collaboration 2015). And evolutionary modeling explains why reruns alone fail until rewards stop paying for raw paper count (Smaldino & McElreath 2016).

Peer review cannot rescue missing custody. Reviewers read a compressed story on $P\_2$ stripped of raw data, code, bench steps, and dead paths. Nobody can audit what was never locked in the box.

---

## 6. Designing Institutions for Severe, Reproducible Discovery

If science slips when World complexity, Archive gaps, and career pay collide, scolding young scholars fixes nothing. **Rebuild the three planes together:**

| Mediation Plane | Fragile Prestige-Driven Research System | Resilient Discovery & Metascience Architecture |
| :--- | :--- | :--- |
| **World ($P\_1$): Experimental & Exploratory Rigor** | Unblinded, underpowered confirmatory claims; conflating post-hoc exploration with severe testing; rigid paradigm bans killing immature ideas | Mandatory blinding, randomization, and *a priori* sizing for confirmatory claims (Errington et al. 2021b); explicit separation of labeled Feyerabendian exploration from confirmatory trials (Feyerabend 1970; Popper 1959 [1934]); Lakatosian sunset clocks exposing degenerating linguistic reinterpretation (Lakatos 1968–1969; Kitcher 1981) |
| **Archive ($P\_2$): Custody, Provenance & Adaptive Safety** | Missing raw data, private code, incomplete methods; off-registry silent pilots and covert post-seal drift; multi-paper hypothesis splitting; exhausted shared holdouts; collider-filtered null suppression | Open protocol, raw-data, and code custody before acceptance (Errington et al. 2021a; Merton 1942); Registered Reports recording unscreened denominators and exploratory pilot registries against Berkson collider bias and silent pilot laundering (Berkson 1946; Pearl 2009); blinded, timestamped public deviation ledgers separating planned steps from post-seal modifications; multiverse and specification-curve publication (Steegen et al. 2016; Simonsohn, Simmons, & Nelson 2020); cross-paper trial and analysis registry IDs preserving the true *e*-BH family denominator (Wang & Ramdas 2022); reusable holdouts pairing per-team, per-epoch privacy-budget caps with verified-entity registration quotas, a hard global epoch privacy-budget ceiling, and scheduled holdout rotation onto freshly sealed validation samples upon epoch exhaustion (Dwork et al. 2015) |
| **Institution ($P\_3$): Incentives, Norms & Independent Audit** | Hiring and grants tied to novel story count and prestige journal crests; sponsor NDA suppression of negative trials; zero penalty for non-reproducible claims; Matthew-effect insulation of senior labs | Funding independent replication arms and adversarial red-team collaborations; recognizing open datasets, validated protocols, and decisive null studies in career evaluation (Bourdieu 2004 [2001]; Daston 1995); statutory anti-suppression clauses forbidding sponsor publication veto and enforcing registry reporting laws rather than trusting voluntary pledges (DeVito, Bacon, & Goldacre 2020; Goldacre et al. 2019); severe error-statistical grading (Mayo 2018) |

Four tight rules plug the favorite workarounds before print. First, log early pilots so dead runs cannot vanish privately before one lucky track gets dressed up as a test. Second, real lab work shifts on the fly, since 67% of started experiments needed edits (Errington et al. 2021a). Blinded, timestamped deviation logs separate planned steps from mid-run changes cleanly. Third, cross-paper registry IDs must link split papers back to one parent family so slicing never shrinks the *e*-BH denominator (Wang & Ramdas 2022).

Fourth, guard shared holdouts against crowding and fake accounts. Per-team, per-epoch privacy caps stop one team from draining the pool. Yet under basic additive differential privacy, $k$ colluding or Sybil accounts spending $\varepsilon\_0$ each incur a privacy-loss bound of at most $k\varepsilon\_0$. So require verified-entity quotas, a hard global epoch ceiling, and fresh holdout swaps once spent (Dwork et al. 2015). Back all four with laws barring sponsors from silencing bad trials.

One warning keeps reform from rotting into red tape. **Every new metric turns into a new sieve** (Daston 1995). Tie budgets straight to open-data badges or replication scores, and labs pad badges with trivial checks, dump junk files, and dodge risky breakthroughs for safe crumbs.

When a research line closes, Stochology audits it with the **strictly *ex-post* co-diagnostic pair** $\mathcal{D}\_{\mathrm{diag}} = \bigl(M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}}\bigr)$. It pairs the minimum of epistemic severity $S\_{\mathrm{epi}}$, resource durability $S\_{\mathrm{vital}}$, and governance accountability $S\_{\mathrm{gov}}$ with outside harm $\Theta\_{\mathrm{basin}}$ pushed onto clinics, patients, or laws. **The minimum is not a weighted sum.** Slick math cannot save unblinded, unshared animal tests, and open files cannot revive a dead, unfalsifiable buzzword. Neither *ex-post* verdict may ever act as a rote guillotine killing bold, clearly labeled Feyerabend probes before tools mature (Feyerabend 1970). Discovery lives when bold aim and strict proof share one roof.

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
3. **Worst-case arbitrary-dependence control (Bonferroni bound):** let $A\_1, \dots, A\_m$ denote false-positive events across a pre-specified family of $m$ marginally valid tests ($\mathbb{P}(A\_j) \le \alpha\_{\mathrm{test}}/m$) with *any* dependence structure, such as correlated specification curves fixed before inspecting outcomes (not adaptively data-selected tests). Setting per-test threshold $\alpha\_{\mathrm{Bonf}} := \alpha\_{\mathrm{test}} / m$ yields, by subadditivity:
   $$\mathbb{P}\\!\left(\bigcup\_{j=1}^{m} A\_j\right) \le \sum\_{j=1}^{m} \mathbb{P}(A\_j) \le m \cdot \frac{\alpha\_{\mathrm{test}}}{m} = \alpha\_{\mathrm{test}}.$$

*(Boundary caveat:* real data-dependent forking paths are correlated and adaptive rather than independent, so $1 - (1 - \alpha\_{\mathrm{test}})^m$ serves as the independent benchmark and strong dependence does not force false-positive probability near $1$. Bonferroni bounds family-wise error conservatively under arbitrary dependence among marginally valid pre-specified tests, not adaptively data-selected ones; large correlated specification families or adaptive holdout reuse call for *e*-BH control using *e*-values valid at the stopping times actually used (Wang & Ramdas 2022) or differentially private reusable holdouts (Dwork et al. 2015).)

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
2. **Berkson collider ($X \to B \leftarrow Y$, null true link):** let $X$ and $Y$ be independent ($\mathrm{Cov}(X, Y) = 0$) and jointly drive selection score $B = \gamma\_X X + \gamma\_Y Y + \varepsilon\_B$ with $\gamma\_X, \gamma\_Y > 0$. Exact conditioning on $B = b$ (restricting to a level slice of published, funded, or hospitalized score) induces a **strictly negative** conditional covariance and correlation:
   $$\mathrm{Cov}(X, Y \mid B) = -\frac{\gamma\_X \gamma\_Y \sigma\_X^2 \sigma\_Y^2}{\gamma\_X^2 \sigma\_X^2 + \gamma\_Y^2 \sigma\_Y^2 + \sigma\_B^2} < 0,$$
   $$\mathrm{Corr}(X, Y \mid B) = -\frac{\gamma\_X \gamma\_Y \sigma\_X \sigma\_Y}{\sqrt{(\gamma\_Y^2 \sigma\_Y^2 + \sigma\_B^2)(\gamma\_X^2 \sigma\_X^2 + \sigma\_B^2)}} < 0.$$
3. **Sign-reversal theorem (positive true effect flipped negative):** suppose $X$ genuinely *causes* $Y$ positively ($Y = \theta X + \eta$ with $\theta > 0$, $\eta \perp X$, $\mathrm{Var}(\eta) = \sigma\_\eta^2 > 0$), while both feed the selection gate $B = \gamma\_X X + \gamma\_Y Y + \varepsilon\_B = (\gamma\_X + \gamma\_Y \theta) X + \gamma\_Y \eta + \varepsilon\_B$ ($\gamma\_X, \gamma\_Y > 0$). Computing the exact Gaussian conditional covariance gives:
   $$\mathrm{Cov}(X, Y \mid B) = \frac{\sigma\_X^2\bigl(\theta \sigma\_B^2 - \gamma\_X \gamma\_Y \sigma\_\eta^2\bigr)}{(\gamma\_X + \gamma\_Y \theta)^2 \sigma\_X^2 + \gamma\_Y^2 \sigma\_\eta^2 + \sigma\_B^2}.$$
   Therefore, exact conditioning on the collider $B = b$ **reverses the true positive relationship into a negative observed correlation** ($\mathrm{Cov}(X, Y \mid B) < 0$) if and only if:
   $$\theta \sigma\_B^2 < \gamma\_X \gamma\_Y \sigma\_\eta^2.$$
   In particular, as gate selection tightens ($\sigma\_B^2 \to 0$), sign reversal occurs for *every* finite positive causal effect $\theta > 0$ whenever unexplained outcome variance $\sigma\_\eta^2$ remains positive.
4. **Binary OR-gate case (Berkson 1946):** for independent binary traits $X \sim \mathrm{Bernoulli}(p\_X)$ and $Y \sim \mathrm{Bernoulli}(p\_Y)$ ($p\_X, p\_Y \in (0, 1)$) entering a cohort whenever $B = \mathbf{1}\lbrace X = 1 \text{ or } Y = 1 \rbrace = 1$, conditioning on $B = 1$ yields $\mathbb{P}(Y = 1 \mid X = 0, B = 1) = 1$ versus $\mathbb{P}(Y = 1 \mid X = 1, B = 1) = p\_Y$, producing an exact negative association jump $\mathbb{P}(Y = 1 \mid X = 1, B = 1) - \mathbb{P}(Y = 1 \mid X = 0, B = 1) = -(1 - p\_Y) < 0$ despite total population independence.

*(Domain boundary:* Gaussian conditional covariance formulas hold exactly under multivariate normality and **exact conditioning $B = b$**, where sign reversal becomes universal as $\sigma\_B^2 \to 0$. **Threshold truncation ($B > c$)** does not universally preserve sign reversal even under multivariate normality: for independent standard Gaussians $X, \eta$ with $Y = X + \eta$ and $B = X + Y$, exact conditioning yields $\mathrm{Cov}(X, Y \mid B) = -1/5 < 0$, whereas threshold truncation yields $\mathrm{Cov}(X, Y \mid B > 0) = 1 - 12/(5\pi) > 0$. Under threshold gates such as journal acceptance cutoffs, both sign and magnitude depend on the selection rule and tail shape.)

### 4. Non-Commutation of the Four Discovery Valves and Dual-Clock Demarcation

Order an inquiry state across the five-stage sequence $[B\_1, V\_1, V\_2, V\_3, V\_4]$: vital-clock preemption $B\_1$ (halting fail-closed with $K\_{\max} := 0$ and no safety certification or corroboration output **unless** both clocks are finite, positive, independently certified reals (never lineage-supplied) and $\mathrm{TTR}\_{\mathrm{eff}} < \mathrm{TTS}\_{\mathrm{lower}} \le H\_{\mathrm{ruin}}$, covering non-finite, undefined, unbounded, lineage-supplied, or non-positive clocks, any state in the indeterminate band $[\mathrm{TTS}\_{\mathrm{lower}}, \mathrm{TTS}\_{\mathrm{upper}}]$, any $\mathrm{TTR}\_{\mathrm{eff}} > \mathrm{TTS}\_{\mathrm{upper}}$, and any $\mathrm{TTS}\_{\mathrm{lower}} > H\_{\mathrm{ruin}}$, under a persistent non-expiring `T7` halt latch cleared solely by a look-through-independent ratifier satisfying cooling-off criteria; specializing to exact $\mathrm{TTS}\_{\mathrm{survival}}$ when known), counter-inductive opening $V\_1$ (quarantining closed frames that exclude external challenge), paraconsistent journal containment $V\_2$ (quarantining both unresolved contradiction state $\mathbf{b}$ and unfilled archival gap $\mathbf{n}$ without classical explosion, rejecting the false-only record $\mathbf{f}$ distinct from quarantined $\mathbf{n}$ and $\mathbf{b}$, and advancing only classically resolved $\mathbf{t}$), externally custodied *ex-ante* protective-belt budgeting $V\_3$ (minimum review latency $\tau\_{\mathrm{patch},\min} > 0$ is fixed *ex ante*; the owner- and funder-independent adjudicator freezes $K\_{\max}$ before the first anomaly under the necessary resource count ceiling $K\_{\max} \le \lfloor \mathrm{TTS}\_{\mathrm{lower}} / \tau\_{\mathrm{patch},\min} \rfloor$, defaulting to $K\_{\max} := 0$ if $\mathrm{TTS}\_{\mathrm{lower}}$ is not a finite independently certified positive real, while the sufficient scheduling guarantee for exhaustion strictly preceding ruin requires certified cumulative upper-bound latency $T\_{\mathrm{overhead}} + \sum\_{j=1}^{K\_{\max}} \bar{\tau}\_j < \mathrm{TTS}\_{\mathrm{lower}} \le H\_{\mathrm{ruin}}$; successors inherit $K\_{\max}$ and $k\_{\mathrm{patches}}$ across consolidated beneficial-owner, asset-sale, and nominee lineage alongside core claim and hazard class, incrementing $k\_{\mathrm{patches}}$ by default and rejecting $k\_{\mathrm{patches}} > K\_{\max}$), and deflated severe testing $V\_4$ (failing closed outside $\alpha\_{\mathrm{test}} \in (0, 1)$ and $E \ge 0$, certifying corroboration only when $E/(K\_{\max} + 1) \ge 1/\alpha\_{\mathrm{test}}$).

1. **Strict non-commutation:** Suppose a candidate claim clears the deflated severe-test inequality $E/(K\_{\max} + 1) \ge 1/\alpha\_{\mathrm{test}}$ with valid $\alpha\_{\mathrm{test}} \in (0, 1)$ and positive clocks. Under genuine permutations moving $V\_4$ ahead of $B\_1$, $V\_1$, $V\_2$, or $V\_3$ with terminal first-exit semantics (so an early passing $V\_4$ issues a terminal verdict), pairing that passing score respectively with $\mathrm{TTS}\_{\mathrm{lower}} \le \mathrm{TTR}\_{\mathrm{eff}}$, a closed unchallengeable frame, an unresolved archival conflict $\mathbf{b}$, or an overrun patch count $k\_{\mathrm{patches}} > K\_{\max}$ yields four witness cases of verdict reversal: the canonical sequence outputs vital halt, reopening quarantine, paraconsistent quarantine, or degeneration rejection, whereas the permuted sequence falsely outputs corroboration.
2. **Dual-clock demarcation:** Let $T\_{\mathrm{appraisal}}$ denote the latency required for retrospective historical assessment of a research programme (Lakatos 1970; 1971), and let $\mathrm{TTS}\_{\mathrm{upper}}$ certify an upper bound on the actual absorbing-ruin hitting time $H\_{\mathrm{ruin}}$ under uninterrupted depletion ($H\_{\mathrm{ruin}} \le \mathrm{TTS}\_{\mathrm{upper}}$; distinct from the lower bound $\mathrm{TTS}\_{\mathrm{lower}}$ needed to certify timely intervention $\mathrm{TTR}\_{\mathrm{eff}} < \mathrm{TTS}\_{\mathrm{lower}} \le H\_{\mathrm{ruin}}$). Whenever $\mathrm{TTS}\_{\mathrm{upper}} < T\_{\mathrm{appraisal}}$, both $H\_{\mathrm{ruin}} - T\_{\mathrm{appraisal}} < 0$ and $\mathrm{TTS}\_{\mathrm{upper}} - T\_{\mathrm{appraisal}} < 0$ verify that absorbing ruin precedes the arrival of retrospective rationality.
3. **Provisional empirical-standing and citation-ban clause (migrated verbatim from Layer 1):** Collapse Propositions 1–3 and the five canonical falsifiers ($F\_1$–$F\_5$) carry **zero empirical corroboration today**, and cannot be cited as established empirical warrants or live regulatory cut-offs until pre-registered empirical datasets seal under look-through-independent external custody **and corroborated tests complete** within an adjudicator-declared horizon bounded above by a finite, independently certified $\mathrm{TTS}\_{\mathrm{lower}}$; sealing alone remains strictly provisional ([Reflexive Brakes and the Five Canonical Falsifiers](38-reflexive-brakes-and-the-five-canonical-falsifiers.md)).

See [Appendix A](appendix-a-mathematics.md) (§A.10.6) for the companion global-null Ville deflation and unrenormalized harmonic divergence derivations.

---

## Bridge

Examining science and metascience exposes how fragile the Archive becomes whenever career incentives reward dramatic positive surprises, analytical pipelines remain hidden behind missing code and incomplete methods, and selective publication gates act as Berkson colliders skewing our view of reality. Nowhere do those epistemic defects extract a steeper human price than at the bedside and inside public-health emergencies, where diagnostic tests, unblinded preclinical promises, scarce hospital beds, and rapidly mutating pathogens collide with irreversible biological clocks. [Medicine, Epidemics, and Triage Under Irreversible Clocks](43-medicine-epidemics-and-triage-under-irreversible-clocks.md) enters the clinic and the epidemic curve, showing how exponential transmission, presymptomatic spread, unrepresentative genomic databases, and tragic allocation choices test every safeguard when hesitation costs lives measured in hours.
