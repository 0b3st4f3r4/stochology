# Part VI — Introduction

<figure class="stoch-art-plate stoch-art-plate--hero" data-part="part-vi">
  <div class="stoch-art-plate-media">
    <img src="plates/part-vi-plate.jpg" alt="Part VI artistic plate — hand-drawn technical pen-and-ink and watercolor wash illustration on warm ivory paper showing a slender walnut-and-brass arrow with hatched feather fletching flying diagonally along a dotted drafting axis cleanly through seven aligned concentric rings tinted with warm solar-ochre wash" width="848" height="1219" fetchpriority="high" decoding="async">
  </div>
  <figcaption class="stoch-art-plate-copy">
    <div class="stoch-art-plate-head">
      <span class="stoch-art-plate-kicker">Part VI · Chapters 86–92 · T1–T7</span>
      <span class="stoch-art-plate-mark" aria-hidden="true">VI</span>
    </div>
    <div class="stoch-art-plate-body">
      <strong class="stoch-art-plate-title">The Trajectory of Aim</strong>
      <span class="stoch-art-plate-deck">Single-shot laminar anatomy from pre-draw framing to post-impact verdict, isolating one guard site per chapter along irreversible flight.</span>
    </div>
  </figcaption>
</figure>

## From layers to a single flight

Pausing an ultra-slow-motion replay of an archery shot seven times between lifting the bow and pulling the arrow from the target turns one continuous flight into seven inspectable moments. Across the three planes of the mediation circuit, **World** ($P\_1$, real physical events), **Archive** ($P\_2$, records and tests), and **Institution** ($P\_3$, rules and power), there are $n = P(P - 1) + 1 = 7$ guard sites for $P = 3$ (six directed crossings between distinct planes plus one closure check). Instead of scaling across more domains, **laminar** (smooth, one-guard-at-a-time) analysis slows down one chronological shot from pre-draw framing to post-impact audit, isolating a single guard site per chapter.

That single-shot lens recalls Antipater of Tarsus's classical archer, who separates disciplined internal aim (*télos*) from the external target or mark (*skopós*, distinct from *teûxis*, the act of actually hitting it) (witnessed across distinct roles in Stobaeus *Ecl.* II.76.9–15 and II.47.7–11, 1884; Plutarch *De comm. not.* 1070f–1071e, *c.* 100 CE; and Cicero *De Finibus* III.22, 45 BCE). It converges with Sunzi's self-secured stance before battle (*Art of War* Ch. 4; Griffith 1963) and the *Bhagavad Gītā*'s disciplined action freed from clinging to outcomes (2.47; Radhakrishnan 1948).

Two Indigenous temporal traditions sharpen that same discipline without flattening ancestral time into a single projectile. Aymara *Qhipnayra* places the visible past (*nayra*) before one's eyes while the unseen future (*qhipa*) stands behind (Núñez & Sweetser 2006; Rivera Cusicanqui 2012). Māori *Whakataukī* similarly teaches *Kia whakatōmuri te haere whakamua* ("I walk backwards into the future with my eyes fixed on my past"; Rameka 2016).

## Three tapes in one step: what was prepared, what happened, what was written down

The formal grammar records each shot at step $t$ as a triple $\sigma\_t = (\mathbf{u}\_t, \mathbf{w}\_t, \mathbf{m}\_t)$ (the **step tuple**), keeping three distinct kinds of information apart:

**$\mathbf{u}\_t$: What was prepared (the control tape, *télos*).** These are the pre-shot commitments sealed *before* impact, fixing which questions enter the record (**ledger**), which pass/fail cutoffs ($\boldsymbol{\tau}$) govern action, and which brakes stay armed.

**$\mathbf{w}\_t$: What happened outside (the contingency tape).** These are the external events that unfold *after* release, such as crosswinds, shocks, or deflections away from the mark (*skopós*). The five-stage acceptance predicate $\mathcal{A}$ (the ordered checklist grading step $t$ using $\mathbf{u}\_t$, $\mathbf{m}\_t$, and $\boldsymbol{\tau}$, assuming no pre-seal rigging) never peeks at $\mathbf{w}\_t$ when grading whether preparation met its own rules.

**$\mathbf{m}\_t$: What was written down (the native margins).** These are the seven numeric health readings logged across the circuit's seven guard sites (partitioned `3/2/2` across the **Epistemic**, **Vital**, and **Governance** axes) before pass/fail thresholds run.

Once step $t - 1$ finishes ($t > 1$), whatever happened outside ($\mathbf{w}\_{t-1}$) pushes forward physically into step $t$'s reserve $R\_t$, archive $O\_t$, queue state $Q\_t$, cumulative wear $W\_{\mathrm{allostatic}, t}$, and external spillover capacity. That spillover capacity is audited strictly *ex post* (looking backward after a run ends) through **reception-perimeter headroom** $\Theta\_{\mathrm{basin}, t}$, checking whether an institution stayed solvent locally only by shifting harm onto outside communities or ecosystems. Inside step $t$ itself, **pre-shot custody** (locking records before outcomes arrive) keeps preparation separate from luck.

## Slow-motion walk from `T1` through `T7`

Each chapter isolates one guard site in index order (`T1`–`T7`; note that `T2` tests numbers produced earlier by `T3`'s **transduction**, turning physical events into written counts) so each theorem stands clear before all seven sites collide at once. Here is what each term in the table guards against:

- **Door bias & standpoint gaps (`T1`):** picking an entrance question or omitting affected voices so the answer is tilted before testing starts.
- ***e*-processes, Manski bounds, & $\mathrm{DRO}$ (`T2`):** **anytime-valid *e*-processes** (running evidence scores safe to check repeatedly), **sharp Manski bounds** (tightest honest range under missing data), and **distributionally robust optimization ($\mathrm{DRO}$)** (optimizing for worst-case probability distributions inside a distance-measured safety ball around a baseline distribution). Offline $\mathrm{DRO}$ breaks in distinct ways: **Kullback–Leibler (`KL`)** divergence balls (which only reweight existing support) miss unseen spikes outside the data and turn vacuous (blowing up toward $+\infty$) around **population** heavy-tailed distributions with no finite moment-generating function (whereas finite samples cap at the largest observed value); **Wasserstein-1** transport balls (measuring average moving cost across outcomes, including unseen ones) fail when their radius shrinks too small or when rules shift the target distribution.
- **$\mathrm{MNAR}$, $\mathrm{CVaR}\_p$, design effects, & vintages (`T3`):** **missing not at random ($\mathrm{MNAR}$)** (gaps tied to the hidden value itself), **conditional value at risk ($\mathrm{CVaR}\_p$)** (average loss inside the worst $p$ tail), **additive design effects** (extra error from clustered sampling), and **data vintages** (when an observation occurred versus when it was logged).
- **Box checks, scale warps, & heavy tails (`T4`):** **invariant box checks** (separate pass/fail thresholds per axis) versus **scale-warped rankings** under curved losses and **power-law heavy tails** (extreme shocks far bigger than bell-curve averages expect).
- **Variance drain & allostatic wear (`T5`):** shrinking safety buffers from random swings and cumulative biological or physical stress before recovery finishes.
- **Goodhart gaming & performative drift (`T6`):** targets losing accuracy once people optimize them (Goodhart) or rules actively reshaping the behavior they try to measure (**performative drift**).
- **External custody, non-commutation, minimum bias, & $\mathrm{IUT}$ (`T7`):** locking records with an outside guardian, **forbidding commuting stages** (running the five grading steps in strict order), **bounding minimum bias** (the downward finite-sample plug-in bias from taking $\min$ across noisy estimates, even with unbiased inputs and zero omissions), and **intersection-union testing ($\mathrm{IUT}$)** (testing each safety requirement separately at error limit $\alpha$ with no Bonferroni split and accepting only when *every* one clears simultaneously: $3$ axes for `T7` closure, or any number $k$ of checks in general).

| Chapter | Guard & Crossing | Moment of the Shot | What This Chapter Protects |
| :--- | :--- | :--- | :--- |
| [Chapter 86](86-posture-before-bowstring-draws.md) | `T1` ($P\_3 \to P\_2$) | Before draw | Honest questions, standpoint-gap disclosure, and door-bias checks committees cannot average out |
| [Chapter 87](87-aiming-against-counterfactual-winds.md) | `T2` ($P\_2 \to P\_1$) | Aiming | Continuous *e*-process tests, sharp Manski bounds, and why offline $\mathrm{DRO}$ balls break |
| [Chapter 88](88-what-the-wind-leaves-on-stone.md) | `T3` ($P\_1 \to P\_2$) | Counting | Selective archives, additive design effects, unseen counts, vintages, and $\mathrm{MNAR}$ $\mathrm{CVaR}\_p$ tails |
| [Chapter 89](89-curvature-of-the-flight-path.md) | `T4` ($P\_2 \to P\_3$) | Formalizing | Invariant box checks vs. scale-warped rankings under curved losses and power-law heavy tails |
| [Chapter 90](90-crosswind-clock-and-vessel.md) | `T5` ($P\_1 \to P\_3$) | Racing the clock | Survival time beating recovery across variance drain, queues, allostatic wear, and ruin bounds |
| [Chapter 91](91-when-the-target-reads-the-archer.md) | `T6` ($P\_3 \to P\_1$) | Reactive release | Goodhart gaming, performative $\mathrm{DRO}$ collapse, oscillating rules, and perimeter strain |
| [Chapter 92](92-sealed-bow-and-uncommuted-verdict.md) | `T7` (Closure) | Sealing the verdict | External custody of $\mathbf{u}\_t$, ordered five-stage grading, minimum bias, and $3$-axis $\mathrm{IUT}$ |

## What laminar isolation leaves open

Walking `T1` through `T7` one by one assumes framing ends before release, archive counts (`T3`) cleanly feed tests (`T2`), and scoring charts stay single-period. It also assumes deliberate human review is not overwhelmed (contextualized by Zheng & Meister's 2025 ballpark $10$ bits/s inferred behavioral throughput figure, rather than a directly measured judgment limit, with individual Table 1 tasks exceeding it) and that temporary **Reflexive Brake 3** actions (bounded *kairós* fast-paths, defensive buffer releases, and emergency freezes) expire on schedule instead of hardening into permanent rule.

That laminar baseline clarifies door bias (`T1`), $\mathrm{DRO}$ failure (`T2`), $\mathrm{MNAR}$ tail saturation (`T3`), **chart invariance** (`T4`), **survival preemption** (`T5`), **performative drift** (`T6`), and **five-stage non-commutation** beside $\mathrm{IUT}$ (`T7`). Under **Ordinal Level Comparability (`OLC`)**, which axis ranks lowest ($\arg\min$) stays unchanged under any common strictly increasing recoding of $[0, 1]$ that fixes $0$ and $1$, *without* requiring equal spacing (cardinal unit differences or ratios). Part VII then drops laminar isolation to study **simultaneous superposition** (all seven guards colliding at once).

Each chapter opens on a concrete scene tied to its guard site, pairs the recurring seven-dot guard-site track with plain-words bridges beside dense equations, names where laminar protection breaks, and places an ungraded practice audit right before its closing bridge. Begin at the bowstring before it draws in [Chapter 86](86-posture-before-bowstring-draws.md).
