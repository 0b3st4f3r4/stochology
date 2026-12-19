# Decision, Loss, Threshold

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology CH36 · THRESHOLDS — Decision, Loss, Threshold">
  <defs>
    <linearGradient id="ch36-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <radialGradient id="ch36-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.22"/>
      <stop offset="48%" stop-color="#fb7185" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#e11d48" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ch36-triad-stroke" x1="18" y1="24" x2="110" y2="104" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="var(--logo-gold, #f59e0b)" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.85"/>
    </linearGradient>
    <linearGradient id="ch36-fill" x1="22" y1="30" x2="106" y2="98" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)" stop-opacity="0.26"/>
      <stop offset="48%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.26"/>
    </linearGradient>
    <linearGradient id="ch36-ink-curve" x1="20" y1="66" x2="108" y2="66" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-ink, #0f172a)"/>
      <stop offset="50%" stop-color="var(--logo-sub, #1d4ed8)"/>
      <stop offset="100%" stop-color="var(--logo-ink, #0f172a)"/>
    </linearGradient>
    <radialGradient id="ch36-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#475569"/>
    </radialGradient>
    <linearGradient id="ch36-gold-mira" x1="54" y1="48" x2="84" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="45%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </linearGradient>
    <radialGradient id="ch36-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#e2e8f0"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </radialGradient>
    <radialGradient id="ch36-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="ch36-ring-epi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <radialGradient id="ch36-core-epi" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="45%" stop-color="#3b82f6"/>
      <stop offset="100%" stop-color="#1d4ed8"/>
    </radialGradient>
    <linearGradient id="ch36-ring-vital" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6ee7b7"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
    <radialGradient id="ch36-core-vital" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#a7f3d0"/>
      <stop offset="45%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <linearGradient id="ch36-ring-gov" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <radialGradient id="ch36-core-gov" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="45%" stop-color="#f43f5e"/>
      <stop offset="100%" stop-color="#be123c"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#ch36-glow)"/>
    <circle cx="64" cy="66" r="42" stroke="var(--logo-ticks, #64748b)" stroke-width="1.2" stroke-dasharray="3 3" stroke-opacity="0.45"/>
    <line x1="24" y1="94" x2="104" y2="38" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.8" stroke-linecap="round"/>
    <line x1="24" y1="46" x2="104" y2="86" stroke="var(--logo-blue, #2563eb)" stroke-width="2.8" stroke-linecap="round"/>
    <line x1="64" y1="28" x2="64" y2="104" stroke="url(#ch36-gold-mira)" stroke-width="1.8" stroke-dasharray="3 2.5" stroke-linecap="round"/>
    <line x1="24" y1="66" x2="104" y2="66" stroke="url(#ch36-gold-mira)" stroke-width="1.8" stroke-dasharray="3 2.5" stroke-linecap="round"/>
    <circle cx="24" cy="46" r="6.6" fill="url(#ch36-node-well)" stroke="url(#ch36-ring-epi)" stroke-width="2.4"/>
    <circle cx="24" cy="46" r="2.8" fill="url(#ch36-core-epi)"/>
    <circle cx="104" cy="38" r="6.6" fill="url(#ch36-node-well)" stroke="url(#ch36-ring-gov)" stroke-width="2.4"/>
    <circle cx="104" cy="38" r="2.8" fill="url(#ch36-core-gov)"/>
    <g>
      <circle cx="64.00" cy="66.00" r="6.90" fill="url(#ch36-gold-core)"/>
      <circle cx="64.00" cy="66.00" r="3.84" fill="url(#ch36-gold-mira)" stroke="#334155" stroke-width="0.96"/>
      <circle cx="64.00" cy="66.00" r="2.10" fill="url(#ch36-pupil)"/>
      <circle cx="62.80" cy="64.80" r="0.96" fill="#ffffff"/>
      <circle cx="65.14" cy="67.14" r="0.42" fill="#ffffff" fill-opacity="0.72"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PART III · FOUNDATIONS OF JUDGMENT</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH36 · THRESHOLDS</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="18.5" font-weight="800" letter-spacing="0.95">DECISION, LOSS, THRESHOLD</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#ch36-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="400" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.2"/>
    <circle cx="400" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <circle cx="415" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="430" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="445" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-green, #10b981)" stroke-width="2.0"/>
    <circle cx="445" cy="78" r="1.6" fill="var(--logo-green, #10b981)"/>
    <circle cx="460" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="475" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="490" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.0"/>
    <circle cx="490" cy="78" r="1.6" fill="var(--logo-crimson, #e11d48)"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">MINIMAX REGRET · PAUKER–KASSIRER CRITICAL ODDS · VALUE OF INFORMATION</text>
  </g>
  </svg>
</figure>

## By the end of this chapter you can

1. Separate the estimated chance of a hazard from the ledger of real-world harms and outlays, explaining how cost–loss and expected-regret cutoffs depend on consequences and who bears them (`P1`).
2. Partition diagnostic choices into waiting, testing, or acting immediately, explain why perfect information peaks in value right near an undecided cutoff, and trace how false alarms saturate live human attention (`P2`).
3. Enforce physical survival headroom, reversibility, and neighborhood consent before considering minimax-regret probes, refusing threshold formulas whenever harms resist a common ledger or rule-induced feedback refuses to settle (`P3`).

*Reading paths:* Read Sections 1 to 6 straight through to [Worked chapter synthesis](#worked-chapter-synthesis) and the [Bridge](#bridge). That entire first pass stays in ordinary language with zero algebraic formulas or symbol tables. Turn to [Technical boundary reference](#technical-boundary-reference) (`A`–`E`) afterward whenever you want the symbol key, exact rules, ambiguity and value-of-information formulas, queueing limits, or testing and feedback equations, and then jump back to the [Bridge](#bridge).

## 1. Actions, states, and the loss matrix

Hours before high tide, two advisors read the exact same modest coastal-surge forecast for a port operations director and urge opposite orders. Closing the berths costs predictable overtime and delayed cargo, while leaving substations energized risks catastrophic flooding and stranded dock crews. If both agree on what the weather archive says, why do their decisions still collide?

Inside this formal decision model (**Raiffa 1968**), each choice combines three distinct pieces: available **actions** you could choose, possible real-world **states** that might actually unfold, and a **loss matrix** scoring the damage when a chosen action meets a true state. Statistical archives supply event chances or interval bounds. Choosing which actions are even on the table, and how heavily each human or economic harm counts, remains a moral and institutional choice.

A loss matrix therefore works like a constitutional ledger. Writing the weights into its boxes, deciding how heavily a false alarm weighs against a missed catastrophe, is never an instrument reading pulled from the ocean. It is a commitment set by whoever holds authority and borne by whoever suffers errors. Policy disputes dressed up as arguments over forecast probabilities often hide clashes over boxes in that matrix, alongside genuine timing, model-fit, and feasibility disputes.

## 2. The cost–loss threshold and the Pauker-Kassirer form

A disciplined decision rule triggers preventive action whenever closing early costs less in expectation than waiting exposed to harm. Write out the four bills on the dock directly: closing on a calm day pays only the protective closure outlay; closing on a storm day pays that same closure outlay plus whatever leftover damage the barriers cannot stop; waiting on a calm day pays zero; waiting on a storm day absorbs full flood damage.

The **cost–loss threshold** sets the average bill of closing equal to the average bill of waiting. If prevented flood damage exceeds the closure outlay, protective action wins once storm likelihood rises above the breakeven share given by closing cost relative to gross prevented storm damage. If even a guaranteed storm fails to repay the closure outlay on this ledger, no probability ever triggers protective closure under this rule (Reference A isolates both cases cleanly).

The **Pauker–Kassirer threshold** (**Pauker & Kassirer 1975**) instead compares **regret** across the two mistakes directly. In calm weather, waiting is the best choice, so closing needlessly creates a **false-alarm regret** equal to what protection wasted above waiting. In storm weather (whenever protecting truly saves more than it costs), protecting is best, so waiting exposes the dock to a **missed-crisis regret** equal to the net extra harm waiting caused compared with closing early. Equal mistake regrets put the cutoff right at half-chance, whereas heavier missed-disaster regrets lower the cutoff steadily toward zero.

Both threshold rules rest on two strict simplifications: all losses sit on **one shared bearer ledger** over one horizon, and evaluating an average storm height works safely only when harms grow in direct proportion without extra curvature. Take two equal tide deviations below and above normal water level: deeper calm-day water clearance adds zero savings to offset electrical switchgear flooding once high water tops the seawall. Once four dock cells already price real physical storm damage in each state, comparing average closure bills against waiting works cleanly regardless of physical curvature; what misleads is feeding an **average water height** into an upward-curving loss schedule (a gap formalized in Reference A), whereas straight-line dollar losses show no curvature gap. Above all, no favorable cost ratio ever overrides non-reciprocal human rights or physical survival margins.

### Two thresholds, two denominators

Why do the two cutoff framing styles still agree when constructed from the same four dock bills? Cost–loss weighs protective outlay against *gross prevented damage* because the port pays its closure bill whether the sea rises or stays calm; expected-regret weighs net false-alarm waste against the *sum of net false-alarm waste and net missed-crisis regret*. Whenever closing adds no hidden calm-day surcharge and missed crisis damage exceeds closure cost, both cutoffs land at the exact same trigger probability. Mixing up gross storm damage for net missed regret falsely shrinks the cutoff whenever protection is worthwhile, fails to forbid pointless closures when outlays exceed storm damage, and skews sample-size planning (Reference A documents this error alongside an engineering sample-size benchmark inspired conceptually by **Keynes 1921**). Worse still, **standpoint divergence** erupts whenever internal port fines sit far below total harm suffered by surrounding coastal neighborhoods: across the gap between residents' safety trigger and the firm's internal trigger, private ledgers stay idle while flooding spills outside the perimeter.

Whereas **Zheng and Meister (2025)** infer an approximate ballpark behavioral task throughput rate near **ten bits per second** across diverse studied tasks (attention context rather than a universal biological upper bound, a directly measured general conscious capacity, or a clinical alert-rate standard), consoles displaying a probability must still separate calm offline review from rapid triage through a two-tier **interface disclosure rule**. Measure actual cue word load, alert backlog, and decision latency locally against remaining surge lead time instead of treating any badge alone as a safety guarantee. Live screens show only a compact triage cue (decision regime, stressed safety axis, uncalibrated or out-of-range quarantine status, and manual halt override), linked in one unblocked step to an off-cue inspection card with four disclosures:

1. **Consequence ratio:** which cutoff rule governs the alert (`cost–loss` or `expected-regret`).
2. **Commitment regime:** whether the state calls for full commitment, holding off, an eligible reversible fractional check, an indivisible switch, or immediate refusal and hazard escalation.
3. **Calibration and uncertainty bounds:** the valid probability range when available, holding back predictions outside observed support instead of quietly guessing beyond data.
4. **Operational natural frequencies:** how many true alarms and false alarms actually appear out of every batch of alerts raised (Section 5).

When a quick diagnostic check exists (like sending a patrol craft to inspect an outer breakwater gauge) that rings during true emergencies more often than it rings during calm weather and earns its keep below expected decision gains before flooding leaves no time to respond, **Pauker and Kassirer (1980)** separate choice into three clear zones:

- **Withhold action:** baseline hazard likelihood sits below the paid-testing floor, so waiting without probing beats paying the test fee even when a positive reading would shift updated risk past the closure cutoff.
- **Run the diagnostic probe:** hazard likelihood falls inside the contested middle band where extra clarity can change the best move and test cost plus turnaround stay worth paying.
- **Act immediately:** hazard likelihood sits high enough that paying test cost or suffering delay makes closing straight away strictly better (even without immediate collapse whenever extra testing costs too much to change minds).

Two daily lessons govern most operational thresholds. First, **consequences set cutoffs, not raw data**: two reasonable advisors sharing identical weather forecasts diverge legitimately whenever one protects fragile neighborhoods cheaply while another pays stiff bills against minor delays. Second, **cutoffs rarely sit at half-and-half**: modest precautions against lethal storm surges justify moving at low chances, whereas demanding courtroom certainty before evacuating low ground confuses legal restraint with disaster defense. Inside binary cost–loss weather-decision models, forecast skill scores also diverge from real decision value: accuracy improvements worth little at extreme thresholds peak near interior cutoffs (**Richardson 2000**).

## 3. Asymmetric loss, standards of proof, and Minimax Regret

Legal systems codify asymmetric consequence ratios into explicit standards of proof, though numbers inside a courtroom ledger differ sharply from physical triage:

1. **Preponderance of the evidence:** Weighing false liability equally against missed accountability puts the abstract threshold at half-chance, though as Chapter 35 showed through **Cohen (1977)**'s Gatecrasher Paradox, bare group rates still require **individualized case weight** before blaming one person.
2. **Clear and convincing evidence:** When false punishment hurts strictly more than missed sanctioning, raising the error-weight multiplier lifts the proof bar steadily above half.
3. **Beyond a reasonable doubt:** **William Blackstone's (1765–1769)** classic maxim that it is better for ten guilty persons to escape than one innocent suffer captures a steep moral asymmetry favoring restraint before criminal conviction (not a literal statutory probability calculator inside positive law).
4. **Learned Hand's negligence rule:** **Judge Learned Hand (1947)** framed civil negligence as skipping safety precautions whenever preventive burden sits below expected harm (**probability times gravity of injury**, mirroring the cost–loss trigger under full mitigation). When corporate **limited liability** caps private legal exposure below full community damage, private safety thresholds drift upward toward inaction while heavy tail risks drop off the balance sheet.

What should a port director do when archive provenance leaves hazard likelihood inside an honest **interval** (partial identification, meaning surviving records still leave several hazard probabilities compatible with the data) rather than a single number? First check hard admissibility gates before ranking anything: if dumping floodwater onto an unconsenting neighborhood breaks consent or physical survival headroom, cross that option off the menu first even when its direct outlay looks cheap. Across the surviving **admissible menu**, multiply the low and high flood chances by **avoided storm damage** (total unprotected storm damage minus whatever residual storm damage still remains if closed) to get a **low and high bracket of average avoided storm damage**, then compare both ends against the same closure bill. Whenever even the low end matches or clears the closure bill (making closure **no worse** at a tie and strictly better above), closing dominates waiting; whenever the high end sits at or below cost, waiting dominates. When the closure bill cuts strictly **inside** that interval (**straddle**), neither extreme beats the other everywhere. Because a fixed action share's **expected loss** shifts along a straight line across hazard probability, its regret against the best admissible binary move traces a **V-shaped (piecewise-linear, convex)** curve across the interval, which still hits its worst peak at one of the two bracket endpoints (`low` or `high`). **Minimax Regret (MMR)** searches across the **admissible menu of actions** (never over ungrounded probabilities alone) to balance worst shortfall at both endpoints across whichever eligible move stays survivable and consented (**Wald 1945; Savage 1954; Manski 2026; Montiel Olea, Qiu, & Stoye 2025**, evaluated over the ambiguity band rather than blindly across unranked statewise guesses).

When a protective measure scales linearly with cost and harm and stays **divisible and reversible** far from ruin (such as prepositioning mobile pumps in part), balancing worst endpoint regret picks a smooth fractional safeguard only if zero, full action, and that middle probe all clear admissibility gates (otherwise recompute both benchmark and choice strictly across remaining legal options, or fall back to a hard safety floor). Even then, watch two limits: adding an unchosen third option can flip which of two existing choices minimax regret prefers even though neither original option changed (violating **independence of irrelevant alternatives**), and re-optimizing midway without pre-commitment can break consistency (**Savage 1954; Manski 2026**). For **indivisible reversible** steps away from ruin, provided both zero and full closure remain admissible, deterministic minimax regret switches once the interval midpoint passes the cutoff (**Manski 2026**); **irreversible** moves near survival cliffs forbid partial probing completely and escalate to full governance review. Under **Ellsberg ambiguity** (**Ellsberg 1961**), cautious actors similarly pause for clear dominance unless reversible probes stay survivable.

### Beyond exogenous robustness: archive provenance and institutional governance

Two mathematical toolkits widen point models without repairing omitted populations or distorted incentives (here **exogenous** means treating hazard chances as fixed from outside rather than shaped by the rule itself). **Entropy-constrained robust control** stretches a single planner's reference probabilities smoothly around seen records (**Hansen & Sargent 2016**), yet misses abrupt shifts lying wholly outside previously recorded patterns (**Hansen & Sargent 2019**). **Distributionally Robust Optimization** treats the collected sample like an empirical bar chart and lets a conceptual adversary either reweight recorded outcomes within a fixed tolerance or shift points slightly inside a set distance budget (detailed with full mathematical conditions and dual formulations in Reference B; **Rahimian & Mehrotra 2019; Mohajerin Esfahani & Kuhn 2018; Duchi & Namkoong 2021**). Reweighting observed ports stays tied to recorded points, and transporting nearby values inside a bound still cannot identify risk for an excluded port community that never entered the archive: partial-identification brackets anchored in archive provenance remain indispensable.

Group scenario studies suffer matching vulnerabilities whenever stakeholders bias weights. Reviewing **Robust Decisionmaking (RDM)** workshops, **Lempert, Popper, and Bankes (2003)** warn that *"Participants can easily manipulate outcomes by lying about the weights they assign to alternative futures."* Across `43` documents covering `37` deep-uncertainty infrastructure case studies, **Bonjean Stanton and Roelich (2021)** found `95%` examined environmental conditions while only `3%` examined policy uncertainties, `3%` examined decision-maker subjectivity, and none incorporated organizational factors into framing the decision space. **Mervyn King (2004)** likewise observed, citing evidence that `65`-year-old men who voluntarily buy annuities live about `20%` longer than other men, that *"A key part of managing risk is the design of institutions that determine the ultimate incidence of risk."* Practically, every threshold cycle runs through seven documented refusal-before-reopening checkpoints (detailed in the worked synthesis below): authority declares affected perimeters and losing parties (`T1`), keeps rival and failure tests active (`T2`), logs missing communities (`T3`), retains any binding safety refusal without off-ledger tradeoffs (`T4`), verifies human response time against the survival clock (`T5`), audits rule-driven behavioral shifts (`T6`), and requires named accountable signoff before closing or reopening (`T7`).

## 4. The Expected Value of Perfect Information (EVPI)

Before spending budget or losing surge lead time chasing extra measurements, ask how much an **instant, error-free oracle** telling you the storm outcome before choosing would lower expected loss. The **Expected Value of Perfect Information (EVPI)** equals the lowest average bill acting blind minus the average best bill if true states arrived before acting (never negative because perfect foresight lets you pick cleanly per state).

In a binary port closure choice, an instant oracle pays most right where you sit **maximally undecided** on the breakeven cutoff, and falls toward zero when risk nears certainty or when protection costs more than storm damage. The **Expected Value of Sample Information (`EVSI`)**, meaning the average bill reduction a noisy real probe achieves before paying its fee or delay, stays **never more than** what an instant oracle yields (**at or below EVPI**, since both can sit at zero under action dominance, or even tie when a coarse sensor signal still settles the exact optimal action); interval probabilities turn that static value into a range.

Keep three sharp boundaries distinct so you never confuse zero signal with zero oracle worth:

1. **Action dominance:** When one move beats all rivals across every plausible state (or hazard risk sits at zero or one), even an instant oracle saves zero (`static EVPI equals zero`).
2. **Signal irrelevance:** Extra sensor readings statistically independent of the full decision-relevant state (revealing neither hazard probability nor optimal damage mitigation) earn **zero sample value (`EVSI equals zero`)**, even while an instant oracle (`EVPI`) would still carry high value.
3. **Deadline expiration:** Collecting, processing, and acting on a slow survey after floodwaters arrive makes that delayed plan **operationally infeasible**, wiping out realizable net gain without reducing the theoretical value an instant oracle would have held.

## 5. Cognitive alert filtering and the information bottleneck

Control-room operators never observe sensor sensitivity or calm-day false-alarm rate inside tidy textbook tables. They see **Positive Predictive Value (`PPV`)**: out of every alarm flashing on the screen right now, what fraction marks a real emergency? Keep **population-level predictive share** distinct from **case-specific updated probability** on the exact same crisis event and time horizon before feeding any number into a threshold.

When crises stay scarce relative to background noise, false alarms flood screens arithmetically. A validation of the proprietary Epic Sepsis Model across `27,697` patients (`38,455` hospitalizations) would have generated alerts on `6,971` of those `38,455` hospitalizations (`18%`), achieving `33%` sensitivity among sepsis hospitalizations paired with just `12%` positive predictive value among hospitalizations crossing the alert cutoff (**Wong et al. 2021**).

Human biology constrains slow conscious deliberation tightly relative to raw peripheral sensory capacity, framed contextually by **Zheng & Meister (2025)**'s ballpark behavioral task throughput estimate near **ten bits per second** across diverse studied tasks (not a universal biological upper bound or a measured hospital service rate). When bursty alert arrivals push deliberation workload toward saturation along a regular heavy-traffic queue family (**Kingman 1961; 1962**), average queue waits grow steeply relative to remaining safety headroom, even though average queue delay still differs from whether any individual alert misses a physical deadline. Presenting counts in **natural-frequency formats** tied to a shared reference group raised the rate of Bayesian solutions on tested diagnostic tasks relative to tested probability formats (**Gigerenzer & Hoffrage 1995**, though many participants still missed Bayesian answers and whether live consoles cut triage time must be tested and measured locally).

Console interfaces must ban **color-only warnings** (pairing shape, layout position, and natural frequencies), **overlapping popups**, and **unbundled sensor bursts** exporting human errors onto neighborhoods. Live triage therefore separates **four distinct alert outcomes** rather than assuming low precision means backlog or indifference:

1. **Queue saturation stall:** operators fail to process the warning before physical safety time expires (must audit alert arrival, start, clearance, and actuation timestamps directly against remaining lead time, since low precision alone never proves queueing).
2. **Timely immediate closure (`Act`):** operators process the warning in time and confirm updated case risk on the matched horizon already clears the immediate-action ceiling, initiating protection straight away.
3. **Contested middle-band follow-up:** operators process the warning in time and find updated risk sits inside the middle testing zone, justifying quick corroboration before the deadline expires.
4. **Rational Bayesian dismissal:** operators process the warning in time and find updated predictive credibility sits safely below the testing floor, validly declining action while keeping frontline overrides open (distinguishing local clearance authority from **Gigerenzer & Hoffrage (1995)**'s diagnostic-format inference findings).

Whenever testing is too slow or too costly to leave an open middle band while waiting remains physically safe, compare updated case risk directly against the active delay-adjusted closure-versus-waiting balance rather than an outdated zero-delay rule; if the survival deadline already excludes waiting as well as testing, drop that binary comparison and pick strictly among remaining feasible protective actions or hold the safety floor.

## 6. The three-regime partition, the wrong recommendation and the fixed point

### The diagnostic band, derived and bounded

Recall the Edwin Smith Surgical Papyrus's ancient three-way triage rule: treat directly, contend with uncertainty, or decline intervention (**Breasted 1930**). Assuming a fixed test policy (act on a positive signal, wait on a negative signal) at zero waiting delay, **Pauker and Kassirer (1980)** set exact lower and upper probability boundaries partitioning waiting, testing, and immediate action. A strict middle testing band opens **if and only if** the test rings during true emergencies more often than during calm periods AND its direct testing fee stays strictly below the peak gain of sample information at the indifference cutoff (so informative tests never earn their keep if testing fees exceed signal gain). Separating signal improvement, testing fees, and waiting delay prevents misrouting: under the symmetric delay model where turnaround wait adds the same extra storm-state harm to both waiting and testing (and none to immediate closure), delay leaves the lower testing floor fixed while pulling down the upper immediate-action ceiling, narrowing the testing band and collapsing testing altogether only if delay grows large enough to push that ceiling to or below the floor (whereas unequal branch delays can shift, flatten, or invert the lower wait-versus-test boundary too, and an expired physical deadline rules out delayed waiting and testing outright).

### The case where the crossed threshold was the wrong decision

Clean threshold arithmetic turns lethal whenever major harm rows sit missing from the loss matrix. In February 1976, a swine-influenza outbreak at Fort Dix, New Jersey caused `1` death, `13` ill soldiers, and serological signs of up to `500` infected recruits (**Neustadt & Fineberg 1978**), alongside documented person-to-person spread in over `200` recruits and recovery of a virus resembling the 1918 pandemic strain (**Sencer & Millar 2006**). A rapid national immunization campaign reached `45` million Americans in `10` weeks (**Sencer & Millar 2006**; over `45` million in federal summaries, **Centers for Disease Control and Prevention 2024**), before halting on `16 December 1976` (**Sencer & Millar 2006; Centers for Disease Control and Prevention 2024**) once surveillance uncovered an attributable Guillain–Barré syndrome risk near `1` in `105,000` vaccinees (**Neustadt & Fineberg 1978**; about `1` extra case per `100,000` in **Centers for Disease Control and Prevention 2024**).

Reconstructing that episode retrospectively on a scalar cost–loss ledger shows the structural failure mode cleanly (without claiming original planners ignored all safety concerns or plugged one literal spreadsheet cell): plugging low per-dose outlay against catastrophic pandemic mortality pushes a simple cost–loss cutoff near zero while later surveillance reveals neurological harms missing from the initial tally. Properly modeled, side-effect harms occurring among healthy non-cases raise false-alarm regret directly, while adverse harms among true cases reduce net preventive benefit, and whenever side-effect harms cannot share a monetary scale with lives at risk, the threshold formula must be withheld (**Neustadt & Fineberg 1978**; **Pauker & Kassirer 1975**).

### When the threshold moves the probability it is compared against

Treating event probabilities as independent of policy cutoffs fails whenever publishing a rule **alters the very behavior you forecast** (**performative prediction**; **Perdomo et al. 2020**). Follow one full loop: port authorities lower a closure cutoff; ship captains rush or hold cargo differently around the new rule; observed congestion probabilities shift; modelers refit predictions and update the threshold again. Instead of settling cleanly, repeated revisions can, among other trajectories, converge to a **fixed point** (which still need not match the social optimum or earn community consent), lock into an **endless bounded cycle** that flips back and forth every round, or **amplify swings explosively**. Guaranteeing a **uniform shrinkage factor strictly below one across the entire valid update range** is a **conservative sufficient guarantee** preventing runaway swings or endless cycles under the conditions of Reference E (whereas merely shrinking individual step differences is not enough to rule out cycles or drift); meanwhile, frontline operators retain halt authority on bounded oscillations rather than waiting for automated equilibrium.

**Mervyn King (2010)** captured why social thresholds depart from physics: in physics, *"there is no-one listening,"* whereas in institutions, *"Outcomes are endogenous to beliefs about the likelihoods of the outcomes."* In **King's (2010)** historical illustration, post-*Titanic* extra-lifeboat mandates contributed alongside stability factors to leaving the steamer *S.S. Eastland* top-heavy before capsizing with around `850` lives lost, while central-bank emergency discount-window borrowing was reported as lagged quarterly averages to curb run stigma (**King 2010**). Within **King (2010)**'s surveyed elicitation studies, respondents' subjective `90%` intervals missed true values half the time, reinforcing this chapter's design case for pairing wide calibrated bands with explicit safeguards rather than brittle point triggers.

### When the threshold should not be used

> **Where the model breaks in practice (Domain boundary):** Cost–loss and expected-regret formulas break down whenever critical harms resist conversion into one common unit over a shared horizon, whenever rules trade upkeep budgets against non-negotiable rights or irreversible ruin, whenever external spillover onto unconsenting neighborhoods disappears from institutional ledgers, or whenever performative loops refuse to stabilize. In plain practice: keep disparate bearer-tagged harms separate instead of ranking incommensurables by scalar regret; whenever harms resist monetization or feedback fails to settle, **suspend the threshold formula**, apply a direct protective floor or halt, and log explicitly why calculation was withheld (**Pauker & Kassirer 1975** emphasize trade-offs stay ethical choices, not sensor meters).

### Worked chapter synthesis

*Trace one refusal-then-reopening port coastal-surge decision across Sections 1 to 6 and the seven checkpoints:*

1. **Declare scope, retain safety refusals, and log missing records before scoring (Sections 1–3, 6):** Before fitting any ratio, named authority declares the horizon, losing parties, and both internal dock bills and surrounding shore harms (`T1`, constructing the shared loss ledger along **Raiffa 1968** alongside this framework's consent and perimeter rules), alongside explicit logs of unreporting bays or excluded neighborhoods (`T3`). Whenever an unpermitted partial drain plan shifts flood risk onto an unconsenting coastal district or burns physical survival margin, retain the binding safety refusal immediately (`T4`, no off-ledger money offset), suspend threshold math, and hold protective gates closed.
2. **Audit uncertainty brackets, turnaround clocks, and live alerts (Sections 3–5):** Whenever reversibility, survival headroom, and consent clear cleanly and only surviving admissible moves remain, audit partial-identification hazard intervals over the **legal menu** (`MMR` never restores excluded districts) while keeping active rival and failure checks live (`T2`). Check **EVPI** only as an instant-oracle ceiling alongside actual buoy turnaround delay (**Pauker & Kassirer 1980**): slow probes arriving past survival lead time become operationally infeasible (reverting to active delay-adjusted closure-versus-waiting comparison only when both waiting and immediate closure remain feasible and admissible, or selecting strictly among surviving feasible moves and the protective floor once the deadline also rules out waiting); verify operator screens measure arrival, clearance, and actuation timestamps against remaining survival time while protecting frontline halt authority (`T5`) and separating queue stalls, immediate closures, middle-band tests, and rational Bayesian dismissals (**Wong et al. 2021; Gigerenzer & Hoffrage 1995; Zheng & Meister 2025**).
3. **Challenge side effects, behavioral loops, and signed reopening (Section 6):** Inspect side-effect hazards separately per state (crane-lock or evacuation injuries; **Neustadt & Fineberg 1978**) and audit whether announced rules triggered vessel-rush shifts or endless oscillating revisions (`T6`, **Perdomo et al. 2020; King 2010**). Only when affirmative contraction stability evidence holds over the admissible deployment range (ruling out unresolved bounded oscillations as well as runaway swings), rival and performative challenges close cleanly with all dissenting objections preserved intact, restored physical buffers and community consent stand verified, and a concrete permissible operational plan replaces any refused diversion can a named accountable officer formally sign reopening (`T7`, without ever readmitting an option whose physical deadline has expired) or **optionally** resolve an admissible straddle (`close early`, `partial pump staging`, or `wait`) via minimax regret; otherwise keep threshold formulas suspended under the direct safety floor.

> **Practice audit (no answer key):** Inspect one operational alert cutoff or dispatch threshold in your workplace. On the world plane (`P1`), does waiting for a test burn past **survival headroom** (the physical buffer and lead time remaining before irreversible ruin), or omit side-effect harms caused by the intervention itself? On the archive plane (`P2`), do live consoles show **natural-frequency predictive credibility** (confirmed crises out of every batch of raised alerts) and a **partial-identification bracket** (lowest and highest hazard shares supported by the surviving record) within local latency bounds, separating queue backlog from immediate action and rational dismissal? On the institutional plane (`P3`), do internal fines match total community harms (`internal corporate penalties versus community-wide damage`), do harms fit one honest common ledger without unconsented spillover, and could announcing the threshold shift or cycle the odds it monitors?

### Technical boundary reference

#### Symbol concordance across Sections 1–6

| Symbol | Role | Distinct From |
| :--- | :--- | :--- |
| $p^\ast\_{\mathrm{CL}}, p^\ast\_{\mathrm{PK}}$ | Cost–loss vs. regret cutoff (A) | $C/(\eta L)$ vs. $C\_{\mathrm{FP}}/(C\_{\mathrm{FP}}+L\_{\mathrm{FN}})$ |
| $p^\ast\_{\mathrm{test}}, p^\ast\_{\mathrm{treat}}$ | Test floor vs. act ceiling (E) | $p^\ast\_{\mathrm{PK}}$, delayed $p^\ast\_{\mathrm{AW}}$ |
| $a^\ast\_{\mathrm{MMR}}, \mathcal{L}(a,s)$ | Admissible probe in $\mathcal{A}\_{\mathrm{adm}}$ (B) | Loss cell $\mathcal{L}(a,s)$ |
| $\pi, \pi\_0$ | Screening prevalence in `PPV` (D) | Prior in `EVPI` (C) |
| $p\_{\mathrm{post}}, \mathrm{PPV}$ | Case posterior risk (D) | Cohort alert `PPV` |
| $\rho\_{\mathrm{cog}}, \rho$ | Cognitive load $\lambda\_{\mathrm{cog}}\tau\_{\mathrm{cog}}$ (D) | Server load $\lambda/\mu$ |
| $L\_{\mathrm{inst}}, L\_{\mathrm{affected}}$ | Internal corporate loss (A) | Community loss |

#### A. Cost–loss, Pauker–Kassirer, and local sample scale (Sections 1–2)

- **Thresholds (Raiffa 1968; Pauker & Kassirer 1975; Richardson 2000):** On one linear ledger $(\mathcal{A},\mathcal{S},\mathcal{L})$, spending $C>0$ to avert fraction $\eta\in(0,1]$ of damage $L>0$ beats waiting iff $p>p^\ast\_{\mathrm{CL}}$ (tie at $C/(\eta L)$ for $\eta L>C$; tie at $p=1$ if $C=\eta L$; dominated on $[0,1]$ if $C>\eta L$):
  $$p^\ast\_{\mathrm{CL}} = \min\!\left(1,\mkern3mu \frac{C}{\eta L}\right), \qquad p^\ast\_{\mathrm{PK}} = \frac{C\_{\mathrm{FP}}}{C\_{\mathrm{FP}} + L\_{\mathrm{FN}}} = \frac{1}{1 + L\_{\mathrm{FN}}/C\_{\mathrm{FP}}} \in (0, 1)$$
  for net false-positive (`FP`) and false-negative (`FN`) regrets $C\_{\mathrm{FP}}, L\_{\mathrm{FN}} > 0$. Cost–loss (`CL`) equals Pauker–Kassirer (`PK`) iff $L\_{\mathrm{FN}}/C\_{\mathrm{FP}}=(\eta L-C)/C$ ($\eta L>C$; e.g., $C\_{\mathrm{FP}}=C, L\_{\mathrm{FN}}=\eta L-C$); using gross $\eta L$ yields $C/(C+\eta L)<p^\ast\_{\mathrm{CL}}$ and drops the clamp at $1$. Evaluating convex $\phi$ at $\mathbb{E}[X]$ incurs Jensen's gap $\Delta\_J := \mathbb{E}[\phi(X)]-\phi(\mathbb{E}[X])\ge 0$ (zero when affine; rising under convex-order dispersion). Liability truncation $L\_{\mathrm{inst}}\ll L\_{\mathrm{affected}}$ opens divergence on $(p^\ast\_{\mathrm{affected}},p^\ast\_{\mathrm{inst}}]$ when interior; forecast value peaks near interior cutoffs (**Richardson 2000**).
- **Local variance scale (conceptual extension of Keynes 1921):** Near interior $p^\ast=C/(\eta L)\in(0,1)$, one-sided i.i.d. binomial testing against $p\_1=p^\ast(1+\varepsilon\_{\mathrm{rel}})<1$ ($\varepsilon\_{\mathrm{rel}}>0$, $\alpha,\beta\in(0,1)$, $\alpha+\beta<1$, $z\_{1-\alpha}+z\_{1-\beta}>0$, $|p\_1-p^\ast|\ll\min(p^\ast,1-p^\ast)$) gives $n\_0(p^\ast)=\lceil((z\_{1-\alpha}+z\_{1-\beta})/\varepsilon\_{\mathrm{rel}})^2(1-p^\ast)/p^\ast\rceil$ (engineering extension, not Keynes's text). Weight $V=n\_{\mathrm{eff}}/(n\_{\mathrm{eff}}+n\_0)$ (distinct from Ch. 35's $V(x,h)$) drops when $C/(C+\eta L)$ inflates $n\_0$. Two-tier consoles pair a compact live badge with the four-item audit card.

#### B. Proof ratios, Minimax Regret, and DRO (Section 3)

- **Proof ratios (Cohen 1977; Blackstone 1765–1769; Hand 1947):** With $k=C\_{\mathrm{FP}}/L\_{\mathrm{FN}}>0$, $p^\ast\_{\mathrm{PK}}=k/(k+1)$: $k=1$ gives $1/2$ (requiring individualized $V(x,h)>0$; **Cohen 1977**); $k>1$ raises $p^\ast\_{\mathrm{PK}}>1/2$; **Blackstone's (1765–1769)** maxim expresses moral asymmetry, not statutory probability. **Hand (1947)** (`B < PL`) equals $p^\ast\_{\mathrm{CL}}$ at $C=B,\eta=1$, under-protecting under liability caps.
- **Minimax Regret (`MMR`; Wald 1945; Savage 1954; Ellsberg 1961; Manski 2026; Montiel Olea, Qiu, & Stoye 2025):** On $[p\_{L,t},p\_{U,t}]$ with $[L\_t,U\_t]:=[p\_{L,t}\eta L, p\_{U,t}\eta L]$, closing weakly dominates for $L\_t=C<U\_t$ (strictly for $L\_t>C$), abstaining for $U\_t\le C$. Under strict straddle ($p\_{L,t}<p^\ast\_{\mathrm{CL}}<p\_{U,t}$), `MMR` searches only the admissible menu $\mathcal{A}\_{\mathrm{adm}}$. Against $\{0,1\}$, regret $\max(a(C-p\eta L), (1-a)(p\eta L-C))$ is convex piecewise-affine, peaking at $p\_{L,t}, p\_{U,t}$; equating endpoints gives, **iff $\{0,1,a^\ast\_{\mathrm{MMR}}\}\subseteq\mathcal{A}\_{\mathrm{adm}}$** under linear scaling:
  $$a^\ast\_{\mathrm{MMR}} = \frac{p\_{U,t} - p^\ast\_{\mathrm{CL}}}{p\_{U,t} - p\_{L,t}} \in (0, 1).$$
  Under pruning, re-solve $\inf\_{a'\in\mathcal{A}\_{\mathrm{adm}}} \mathbb{E}\_p[\mathcal{L}(a',s)]$ (attained on nonempty finite or compact lower-semicontinuous menus) and minimax action on $\mathcal{A}\_{\mathrm{adm}}$ (else hold the safety floor). At true tie $p\_{L,t}=p\_{U,t}$ with $p\_{L,t}\eta L=C$ ($C\le\eta L$, never clipped $1$ when $C>\eta L$), every $a\in\mathcal{A}\_{\mathrm{adm}}\cap[0,1]$ achieves zero regret. On binary $\{0,1\}$, switch at $(p\_{L,t}+p\_{U,t})\eta L/2=C$ (interior iff $C<\eta L$; wait if $C>\eta L$; tie at $1$ iff $C=\eta L$). IIA fails for $\ge 3$ options and re-optimization breaks dynamic consistency (**Savage 1954; Manski 2026**).
- **Robust control, DRO, governance (Hansen & Sargent 2016; 2019; Rahimian & Mehrotra 2019; Mohajerin Esfahani & Kuhn 2018; Duchi & Namkoong 2021; Lempert, Popper, & Bankes 2003; Bonjean Stanton & Roelich 2021; King 2004):** For i.i.d. $\hat{P}\_N$ on closed convex $\Xi\subseteq\mathbb{R}^m$ ($m\ne 2$, dual norm $\|\cdot\|\_\ast$, $\mathbb{E}[\exp(\|\xi\|^a)]<\infty$, $a>1$, $\beta\in(0,1)$, $c\_1,c\_2>0$), $W\_1$ radius $\varepsilon\_N(\beta)=(\log(c\_1/\beta)/(c\_2 N))^{1/\max\{m,2\}}\le 1$ covers $P$ at $\ge 1-\beta$; $\max\_k \ell\_k(x,\xi)$ (convex in $x$, piecewise-concave u.s.c. in $\xi$) admits Kantorovich/Fenchel epigraph duality over $\lambda\ge 0$ (**Mohajerin Esfahani & Kuhn 2018**). Under $D\_f(Q\parallel\hat{P}\_n)\le\rho\_{\mathrm{div}}$ ($Q\ll\hat{P}\_n$, $f(t)\asymp t^k$, $k>1$, $k\_\ast=k/(k-1)$, regular loss class; **Duchi & Namkoong 2021**), excess risk scales as $n^{-1/(k\_\ast\vee 2)}$ up to logs (distinct from nominal consistency at fixed $\rho\_{\mathrm{div}}>0$). Neither fixes off-support exclusion, RDM weight gaming (**Lempert, Popper, & Bankes 2003**), zero organizational framing in `37` cases across `43` documents (**Bonjean Stanton & Roelich 2021**), or institutional risk incidence (**King 2004**).

#### C. Value of Information (Section 4)

- **Formal `EVPI` and `EVSI`:** With finite expectations and attained minima:
  $$\mathrm{EVPI} = \min\_a \mathbb{E}\_s\bigl[\mathcal{L}(a, s)\bigr] - \mathbb{E}\_s\bigl[\min\_a \mathcal{L}(a, s)\bigr] \ge 0, \qquad \mathrm{EVPI}(\pi\_0) = \min(C,\mkern3mu \pi\_0\eta L) - \pi\_0\min(C,\mkern3mu \eta L).$$
  Binary `EVPI` vanishes if $\eta L\le C$ or $\pi\_0\in\{0,1\}$; it peaks at $C(1-p^\ast\_{\mathrm{CL}})$ for $\pi\_0=p^\ast\_{\mathrm{CL}}$ ($\eta L>C$). With signal-ignoring allowed, $0\le\mathrm{EVSI}\le\mathrm{EVPI}$ (ties under dominance or decisive coarse signals). State independence gives $\mathrm{EVSI}=0$ without altering static `EVPI`; exceeding survival lead time voids probe feasibility without zeroing oracle `EVPI`.

#### D. `PPV` and Kingman delay (Section 5)

- **Predictive value and queueing (Wong et al. 2021; Zheng & Meister 2025; Kingman 1961; 1962; Gigerenzer & Hoffrage 1995):** For $\pi\in(0,1)$ with $\pi\mathrm{Sens}+(1-\pi)\mathrm{FPR}>0$, sensitivity (`Sens`), false-positive rate (`FPR`), and positive predictive value (`PPV`) satisfy:
  $$\mathrm{PPV} = \frac{\pi\mkern2mu\mathrm{Sens}}{\pi\mkern2mu\mathrm{Sens} + (1 - \pi)\mathrm{FPR}}, \qquad \frac{\mathrm{PPV}}{1 - \mathrm{PPV}} = \frac{\pi}{1 - \pi}\cdot\frac{\mathrm{Sens}}{\mathrm{FPR}} \quad (\mathrm{FPR} > 0),$$
  reaching $\mathrm{PPV}=1$ (odds $+\infty$) at $\mathrm{FPR}=0,\mathrm{Sens}>0$. **Wong et al. (2021)** reports across `38,455` retrospective hospitalizations (score `>= 6`) that `6,971` (`18%`) crossed cutoff, yielding `33%` sensitivity and `12%` `PPV` (false-alarm share $1-\mathrm{PPV}$ is distinct from `FPR`). In stationary `GI/G/1` ($\rho\_{\mathrm{cog}}=\lambda\_{\mathrm{cog}}\tau\_{\mathrm{cog}}\in(0,1)$, $c\_a^2,c\_s^2<\infty$; **Zheng & Meister 2025**'s $\sim 10\text{ bits/s}$ ballpark supplies attention context, not a clinical service rate), **Kingman (1962)** bounds mean wait above and **Kingman (1961)** scales heavy traffic as $\tau\_{\mathrm{cog}}\frac{c\_a^2+c\_s^2}{2}\frac{\rho\_{\mathrm{cog}}}{1-\rho\_{\mathrm{cog}}}$ as $\rho\_{\mathrm{cog}}\to 1^-$ (vanishing gap, positive finite limiting mean and variance, uniformly integrable squared increments). Separate timestamp audits from routing by posterior $p\_{\mathrm{post}}$ against $p^\ast\_{\mathrm{AW}}:=C\_{\mathrm{FP}}/(C\_{\mathrm{FP}}+L\_{\mathrm{FN}}+\Delta L\_W)$ (wait delay $p\Delta L\_W\ge 0$). Open bands ($0\le p^\ast\_{\mathrm{test}}<p^\ast\_{\mathrm{AW}}<p^\ast\_{\mathrm{treat}}\le 1$, $D\_{\mathrm{WT}},D\_{\mathrm{TA}}>0$) route to act, test, or dismiss (handling ties separately); collapsed bands revert to $p^\ast\_{\mathrm{AW}}$; expired deadlines leave only feasible actions or the floor. **Gigerenzer & Hoffrage (1995)** raised Bayesian accuracy on tested tasks via natural frequencies; live speed requires local measurement.

#### E. Three-regime bounds and fixed points (Section 6)

- **Testing bounds (Breasted 1930; Pauker & Kassirer 1980):** For the fixed policy (act iff positive, wait iff negative) at zero delay, $R\_{\mathrm{act}}=(1-p)C\_{\mathrm{FP}}$, $R\_{\mathrm{wait}}=pL\_{\mathrm{FN}}$, and $R\_{\mathrm{test}}=C\_{\mathrm{test}}+(1-p)(1-\mathrm{Spec})C\_{\mathrm{FP}}+p(1-\mathrm{Sens})L\_{\mathrm{FN}}$ with sensitivity (`Sens`) and specificity (`Spec`) give:
  $$p^\ast\_{\mathrm{test}} = \frac{C\_{\mathrm{test}} + (1 - \mathrm{Spec})C\_{\mathrm{FP}}}{\mathrm{Sens}\mkern3mu L\_{\mathrm{FN}} + (1 - \mathrm{Spec})C\_{\mathrm{FP}}}, \qquad p^\ast\_{\mathrm{treat}} = \frac{\mathrm{Spec}\mkern3mu C\_{\mathrm{FP}} - C\_{\mathrm{test}}}{\mathrm{Spec}\mkern3mu C\_{\mathrm{FP}} + (1 - \mathrm{Sens})L\_{\mathrm{FN}}}.$$
  For $C\_{\mathrm{FP}},L\_{\mathrm{FN}}>0$ and $\mathrm{Sens},\mathrm{Spec}\in[0,1]$ (label inversion flips $\mathrm{Sens}+\mathrm{Spec}<1$), a strict band $0\le p^\ast\_{\mathrm{test}}<p^\ast\_{\mathrm{PK}}<p^\ast\_{\mathrm{treat}}\le 1$ holds **iff** $\mathrm{Sens}+\mathrm{Spec}>1$ and:
  $$0 \le C\_{\mathrm{test}} < (\mathrm{Sens} + \mathrm{Spec} - 1)\frac{C\_{\mathrm{FP}} L\_{\mathrm{FN}}}{C\_{\mathrm{FP}} + L\_{\mathrm{FN}}} = \mathrm{EVSI}(p^\ast\_{\mathrm{PK}})$$
  (equality ties). With delay harms $p\Delta L\_W,p\Delta L\_T\ge 0$, define $D\_{\mathrm{WT}}:=\mathrm{Sens}\,L\_{\mathrm{FN}}+(1-\mathrm{Spec})C\_{\mathrm{FP}}+\Delta L\_W-\Delta L\_T$ and $D\_{\mathrm{TA}}:=\mathrm{Spec}\,C\_{\mathrm{FP}}+(1-\mathrm{Sens})L\_{\mathrm{FN}}+\Delta L\_T\ge 0$, giving $\mathrm{Wait}-\mathrm{Test}=pD\_{\mathrm{WT}}-(C\_{\mathrm{test}}+(1-\mathrm{Spec})C\_{\mathrm{FP}})$, $\mathrm{Test}-\mathrm{Act}=pD\_{\mathrm{TA}}+C\_{\mathrm{test}}-\mathrm{Spec}\,C\_{\mathrm{FP}}$, and $p^\ast\_{\mathrm{AW}}=C\_{\mathrm{FP}}/(C\_{\mathrm{FP}}+L\_{\mathrm{FN}}+\Delta L\_W)\le p^\ast\_{\mathrm{PK}}$. Equal delay ($\Delta L\_W=\Delta L\_T>0$) fixes $p^\ast\_{\mathrm{test}}$ and lowers $p^\ast\_{\mathrm{treat}}=(\mathrm{Spec}\,C\_{\mathrm{FP}}-C\_{\mathrm{test}})/D\_{\mathrm{TA}}$ ($D\_{\mathrm{TA}}>0$). Unequal delay requires $D\_{\mathrm{WT}}>0$ for lower floor $p^\ast\_{\mathrm{test}}$ (zero numerator gives root $0$; $D\_{\mathrm{WT}}\le 0$ prevents `Wait` losing above an interior floor); $D\_{\mathrm{TA}}=0$ ($\mathrm{Spec}=0,\mathrm{Sens}=1,\Delta L\_T=0$) closes the band ($\mathrm{Test}-\mathrm{Act}=C\_{\mathrm{test}}\ge 0$). Collapse reverts to $p^\ast\_{\mathrm{AW}}$ (Ref D) or the feasible floor. Adverse costs $(\lambda\_0,\lambda\_1)$ map $C\_{\mathrm{FP}}\mapsto C\_{\mathrm{FP}}+\lambda\_0$, $L\_{\mathrm{FN}}\mapsto L\_{\mathrm{FN}}-\lambda\_1$ ($C\mapsto C+\lambda$ iff $\lambda\_0=\lambda\_1=\lambda$), valid only while both stay strictly positive; else re-solve or refuse (**Neustadt & Fineberg 1978; Sencer & Millar 2006; Centers for Disease Control and Prevention 2024**).
- **Fixed points $\theta\_{k+1}=G(\theta\_k)$ (Perdomo et al. 2020; King 2010; Pauker & Kassirer 1975):** Under $p=\Psi(p^\ast)$, uniform Lipschitz $q\in[0,1)$ on complete self-map $G:\mathcal{X}\to\mathcal{X}$ suffices for unique convergence (Banach), but is unnecessary ($x\mapsto x/(1+x)$ on $[0,1]$). Pointwise contraction fails ($x\mapsto x+(1+x)^{-1}$ on $[0,\infty)$); non-contractive maps cycle ($x\mapsto 1-x$ on $[0,1]$). Stability differs from optimality and legitimacy; suspend scalar rules under incommensurability, cycles, or divergence. See the [Bridge](#bridge) next.

## Bridge

Even the cleanest loss matrix, two-tier alert discipline, or guarded threshold formula still inherits whatever biases, leaks, or broken extrapolations sit inside the forecast models feeding it. [Model, Fit, and Error](37-model-fit-and-error.md) tests whether a predictive curve that looks accurate on yesterday's calm archive actually holds on today's storm coast, separating fitting error from data leakage, structural mismatch, and shifting regimes.
