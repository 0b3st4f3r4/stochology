# The Sequential Loop and the Naive Optimizer

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology CH42 · LOOP: The Sequential Loop and the Naive Optimizer">
  <defs>
    <linearGradient id="ch42-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <radialGradient id="ch42-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fbbf24" stop-opacity="0.24"/>
      <stop offset="48%" stop-color="#38bdf8" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#e11d48" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ch42-triad-stroke" x1="18" y1="24" x2="110" y2="104" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="var(--logo-gold, #f59e0b)" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.85"/>
    </linearGradient>
    <linearGradient id="ch42-fill" x1="22" y1="30" x2="106" y2="98" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)" stop-opacity="0.26"/>
      <stop offset="48%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.26"/>
    </linearGradient>
    <linearGradient id="ch42-ink-curve" x1="20" y1="66" x2="108" y2="66" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-ink, #0f172a)"/>
      <stop offset="50%" stop-color="var(--logo-sub, #1d4ed8)"/>
      <stop offset="100%" stop-color="var(--logo-ink, #0f172a)"/>
    </linearGradient>
    <radialGradient id="ch42-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#475569"/>
    </radialGradient>
    <linearGradient id="ch42-gold-mira" x1="54" y1="48" x2="84" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="45%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </linearGradient>
    <radialGradient id="ch42-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#e2e8f0"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </radialGradient>
    <radialGradient id="ch42-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="ch42-ring-epi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <radialGradient id="ch42-core-epi" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="45%" stop-color="#3b82f6"/>
      <stop offset="100%" stop-color="#1d4ed8"/>
    </radialGradient>
    <linearGradient id="ch42-ring-vital" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6ee7b7"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
    <radialGradient id="ch42-core-vital" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#a7f3d0"/>
      <stop offset="45%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <linearGradient id="ch42-ring-gov" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <radialGradient id="ch42-core-gov" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="45%" stop-color="#f43f5e"/>
      <stop offset="100%" stop-color="#be123c"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#ch42-glow)"/>
    <line x1="20" y1="98" x2="108" y2="98" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.6" stroke-linecap="round"/>
    <path d="M 22 68 L 36 98" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.6" stroke-linecap="round"/>
    <path d="M 22 68 C 40 64, 54 76, 68 98" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.2" stroke-dasharray="3.5 2.5" stroke-linecap="round"/>
    <path d="M 22 68 C 46 72, 74 78, 104 82" stroke="var(--logo-blue, #2563eb)" stroke-width="2.4" stroke-dasharray="4 2.5" stroke-linecap="round"/>
    <path d="M 22 68 C 46 58, 74 44, 104 34" stroke="var(--logo-green, #10b981)" stroke-width="3.2" stroke-linecap="round"/>
    <circle cx="22" cy="68" r="6.6" fill="url(#ch42-node-well)" stroke="url(#ch42-ring-epi)" stroke-width="2.4"/>
    <circle cx="22" cy="68" r="2.8" fill="url(#ch42-core-epi)"/>
    <circle cx="104" cy="34" r="6.6" fill="url(#ch42-node-well)" stroke="url(#ch42-ring-vital)" stroke-width="2.4"/>
    <circle cx="104" cy="34" r="2.8" fill="url(#ch42-core-vital)"/>
    <g>
      <circle cx="64.00" cy="66.00" r="6.90" fill="url(#ch42-gold-core)"/>
      <circle cx="64.00" cy="66.00" r="3.84" fill="url(#ch42-gold-mira)" stroke="#334155" stroke-width="0.96"/>
      <circle cx="64.00" cy="66.00" r="2.10" fill="url(#ch42-pupil)"/>
      <circle cx="62.80" cy="64.80" r="0.96" fill="#ffffff"/>
      <circle cx="65.14" cy="67.14" r="0.42" fill="#ffffff" fill-opacity="0.72"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PART IV · THE FRAMEWORK</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH42 · LOOP</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="17.2" font-weight="800" letter-spacing="0.70">THE SEQUENTIAL LOOP AND THE NAIVE OPTIMIZER</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#ch42-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0"/>
    <circle cx="400" cy="78" r="1.6" fill="var(--logo-blue, #2563eb)"/>
    <circle cx="415" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="430" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="445" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="445" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-green, #10b981)" stroke-width="2.2"/>
    <circle cx="445" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <circle cx="460" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="475" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="490" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.0"/>
    <circle cx="490" cy="78" r="1.6" fill="var(--logo-crimson, #e11d48)"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.2" font-weight="600" letter-spacing="0.55">THE COMMUNITY AND THE RESERVE · NAIVE VS. TRIADIC AGENT · ABSORBING RUIN BARRIER</text>
  </g>
  </svg>
</figure>

## By the end of this chapter you can

1. **Recognize in practice ($P\_1$):** Name the four structural realities that separate *The Community and the Reserve* from a resettable Markov decision game, and trace how each breaks a mediation link and Nuclear Triad safeguard.
2. **Audit the record ($P\_2$):** Distinguish surviving from ruined trajectories via terminal reserve, ruin step, and separate external spillover, keeping per-step canonical control separate from strictly *ex-post* $\mathcal{D}\_{\mathrm{diag}}$ folding.
3. **Declare the boundary ($P\_3$):** Determine when carrying drain $h$ turns an idle buffer into a reserve drain, when reversible hard-budget regimes with pre-sealed non-export may drop idle precautionary stock, and when tenure mismatch ($T\_{\mathrm{episode}} \ll \mathrm{TTR}\_{\mathrm{recovery}}$) requires cross-tenure constitutional floors.

Midway through an unfolding run of shifts at *The Community and the Reserve*, a shared neighborhood clinic and emergency storehouse ($P\_1$), patient need spikes in peripheral blocks that barely appear in the ledger, while emergency deliveries drain the shared reserve toward zero. Why does a textbook optimizer fail on this setup before it even updates its plan, and why does hitting empty shelves once end every future shift for good? Having built the three-plane mediation circuit and the Nuclear Triad from static principles, we now trace that trajectory one shift at a time.

Two clinic shifts can share identical printed ledger pages, reporting the exact same tally of visits filled. Yet one shift begins with stocked shelves and rested nurses, while the other opens with empty bins and staff carrying days of exhaustion. Because two states that look alike on paper face very different next-shift prospects whenever reserve stock $R\_t$, caregiver fatigue $W\_{\mathrm{allostatic}, t}$, or prior shutdown differ, predicting tomorrow from the bare tally alone fails.

To formalize why, consider three ingredients behind **standard episodic Reinforcement Learning (Sutton & Barto 2018)**, each operating over steps $t = 0, 1, \dots, T-1$:

- **Sufficient state (the Markov property):** Predicting tomorrow cleanly from today's state holds strictly when that state is **sufficient** for the full transition dynamics. Folding $R\_t$, $W\_{\mathrm{allostatic}, t}$, and shutdown status $\mathrm{ruined}\_t \in \lbrace 0, 1 \rbrace$ into the description restores Markov predictability only if the enlarged tuple captures everything driving transitions, whereas merely adding extra variables is not enough.
- **Absorption versus reset:** Textbook episodes usually reset when a round ends, yet a **Markov** model does not require resettability. Permanent clinic closure can sit directly inside a Markov transition rule: once a run latches shutdown ($\mathrm{ruined}\_t = 1$), no later transition reopens the storehouse.
- **Geometric discounting:** A discount factor $\gamma \in [0, 1]$ weights rewards $k$ steps ahead by $\gamma^k$, so $\gamma = 0$ cares only about the present turn while $\gamma$ near $1$ weights later turns nearly as heavily.

Take that textbook loop out of a resettable game and drop it into an emergency clinic network, a shared water tank, a credit fund, or an evacuation shelter, and four everyday realities break the simplified rules across World ($P\_1$), Archive ($P\_2$), and Institution ($P\_3$):

1. **The archive misses people unevenly ($P\_1 \to P\_2$, *Observe* $T\_3$):** Auditing food shortages in a town by surveying only houses along paved avenues misses the back streets entirely. You never observe true community demand directly: you read a clustered ledger $O\_t$ where whether a household gets written down correlates with how urgent its need is ($\rho\_{R,Y} \ne 0$; Meng 2018). When vulnerable households are under-recorded ($\rho\_{R,Y} < 0$), raw averages look calmer than reality.
2. **Shortages hurt steeply and queues jam near capacity ($P\_2 \to P\_3$, *Formalize* $T\_4$, and $P\_1 \to P\_3$, *Temporal* $T\_5$):** At a grocery store with one open checkout counter, arrivals far below full speed leave the line short, yet crowding close to capacity raises waiting delay rapidly. Under **independent** finite-variance **renewal** ($GI/G/1$) arrivals and service, one result bounds the mean waiting time of any single stable queue from above using utilization slack $1 - \rho\_t$ (Kingman 1962), while another shows asymptotic heavy-traffic scaling proportional to $\rho\_t / (1 - \rho\_t)$ across a regular family of renewal queues approaching saturation (Kingman 1961), ruling out pathological arrival patterns whose rare huge idle gaps keep variance non-zero while waiting drops to zero (exact renewal hypotheses, dependent-arrival exclusions, and Pareto tail regimes $\alpha > 2$, $1 < \alpha \le 2$, and $\alpha \le 1$ appear in Section 1.4, Reference A, and [Appendix D](appendix-d-claim-ledger.md)), while unmet demand ($S\_t > C\_t$) produces steep convex harm.
3. **Public scorecards warp behavior ($P\_3 \to P\_1$, *Perform* $T\_6$):** When managers face high-powered pressure to hit one measured target ($\beta\_{\mathrm{proxy}} \to 1$), people hit the published number by quietly stripping unmeasured care and spare capacity (Holmström & Milgrom 1991; Holmström 2016).
4. **Time runs one way and zero ends the run ($T\_5$ and integral *Liability* $T\_7$):** The storehouse depends on a finite usable physical reserve $R\_t \ge 0$ (starting from $R\_0 > 0, \mathrm{ruined}\_0 = 0$). Once overload or leverage pulls signed closing trial balance to zero or negative ($R\_{t+1}^{\mathrm{bal}} \le 0$), usable physical stock latches permanently at $R\_{t+1} = \max(0,\mkern3mu R\_{t+1}^{\mathrm{bal}}) = 0$, the absorbing ruin flag sets $\mathrm{ruined}\_{t+1} = 1$, and the doors close for every later zero-based action index ($C\_\tau = 0$ for all $\tau > t$). Recovery takes time to notice danger, deliberate across bounded human attention without silencing junior alarms, and physically actuate relief. Whenever valid fresh calibrated survival time ($\mathrm{TTS}\_{\mathrm{survival}}$) fails to strictly beat applicable recovery latency ($\mathrm{TTS}\_{\mathrm{survival}} \le \mathrm{TTR}\_{\mathrm{eff}}$, equality included), halting is mandatory, and even strict clock slack still cannot eliminate rare sudden jumps.

![Visual Map of the Sequential Agent-World-Institution Loop showing a four-box clockwise live mediation circuit across World and Reserve, Filter I Archive, Agent and Institution, and Filter II and III Action and Clocks with an absorbing ruin barrier, plus a separate dashed retrospective fold with zero return arrow](figures/fig-01-sequential-loop.svg)

In the figure, the clockwise loop runs each shift in strict sequence: observe $O\_t$, clear Steps 1 to 4 refusal gates and pre-action seals, act ($A\_t$), and advance world, reserve, and fatigue to $t+1$. Live shifts rely on bitemporal vintages, the **Temporal Vault** (pre-outcome timestamp seals), the **algedonic urgency channel** ($\delta\_{\mathrm{status}} = 0$ on alarm standing; Beer 1972), and **Beer's System $3^\ast$ ($S3^\ast$) sporadic operational audit** (distinct from urgent alerts; Beer 1979, [Chapter 40](40-institution-incentive-metric.md), [Appendix E](appendix-e-lexicon.md)). The dashed bottom box is **strictly retrospective**: $\mathcal{D}\_{\mathrm{diag}} = (M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}})$ never steers live shifts, backs bonuses, or substitutes for proxies, while leaving external falsifiers ($F\_1$ through $F\_5$) and post-close omitted-receptor contestation intact ([Chapter 41](41-the-triad-and-the-minimum.md) §4; [Chapter 50](50-methodological-families-reflexivity.md) §9.5). Surviving runs fold all three triad axes into $M\_{\mathrm{Leontief}}$ alongside separate $\Theta\_{\mathrm{basin}}$; post-survival ruin folds only the two non-vital axes (non-comparable to survivors) plus a separate ruin record; first-step ruin omits $M\_{\mathrm{Leontief}}$ and reports only ruin and $\Theta\_{\mathrm{basin}}$. Reflexive Brakes 1, 2, and 4 plus Brake 3's clawback escrow and post-episode audits stay *ex post*; Brake 3's independently clocked fast-path Step 1 guard (open fenced window, non-renewable sunset, hysteresis deadband, and mandatory `Regime III-B` escalation on breach or expiry) is defined canonically in [Chapter 50](50-methodological-families-reflexivity.md) §9.3.3 and [Chapter 41](41-the-triad-and-the-minimum.md) §5.

*Symbol quick-check:* Reserve $R\_t \ge 0$ (signed balance $R\_{t+1}^{\mathrm{bal}}$, endurance ceiling $R\_0^{\mathrm{care}}$) is distinct from Meng's recording indicator $R \in \lbrace 0, 1 \rbrace$ in $\rho\_{R,Y}$; triad axes $S\_a$ from demand $S\_t$, endurance $S\_{\mathrm{vital}, t}^{\mathrm{care}}$, and Beer's $S3^\ast$; $\rho\_{R,Y}$ from queue utilization $\rho\_t$; and caregiver wear $W\_{\mathrm{allostatic}, t}$ from Kingman's $W(\rho\_t)$. Full concordance sits at the end of Section 1.4.

Section 1.1 builds the shift-by-shift state space; Section 1.2 traces why a naive point optimizer fails across all three planes; Section 1.3 pits it against the guarded triadic agent `(1, 1, 1)` (extending [Chapter 06](06-who-is-missing-from-the-table.md) and [Chapter 35](35-inference-and-evidence.md) §4); and Section 1.4 isolates the queue and reserve boundary equations.

---

## 1.1 The Evolving Environment: "The Community and the Reserve"

A community ledger tracks one clinic across $T \ge 1$ discrete shifts before scaling to larger multi-user commons. The community has $N \ge 1$ households spanning both well-served streets and high-vulnerability clusters; what drives the danger is not exact headcount, only systematic gaps between strata.

- **Latent Community Demand ($S\_t$):** On shift $t \in \lbrace 0, \dots, T-1 \rbrace$, each household $i \in \lbrace 1, \dots, N \rbrace$ has true need $Y\_{t,i} \ge 0$. The true average need per household is $\bar{Y}\_t = \frac{1}{N}\sum\_{i=1}^N Y\_{t,i}$, and total shift demand is $S\_t = \sum\_{i=1}^N Y\_{t,i}$, with heavy-tailed Pareto shocks ($\alpha \le 2$) concentrated in vulnerable strata.
- **Selective Archive Recording ($O\_t$):** Let $\mathbf{I}\_t^{\mathrm{rec}} \in \lbrace 0, 1 \rbrace^N$ record which households appear in the ledger (distinct from physical reserve $R\_t \ge 0$). Writing $R\_i \in \lbrace 0, 1 \rbrace$ for household $i$'s entry (the random variable $R$ in Meng 2018), $\rho\_{R,Y} = \mathrm{Corr}\_{\mathrm{pop}}(\mathbf{I}\_t^{\mathrm{rec}}, \mathbf{Y}\_t)$ is the finite-population correlation between recording and true need whenever both vary. An empty archive leaves $\bar{O}\_t$ absent; a full census or constant need leaves $\rho\_{R,Y}$ undefined (never imputed as zero); neither large sample size nor `DEFF` removes selection bias; and $\rho\_{R,Y} = 0$ still does not certify ignorable missingness on unmeasured variables. When peripheral clinics log fewer rows in hard-hit blocks ($\rho\_{R,Y} < 0$), $\bar{O}\_t$ sits below $\bar{Y}\_t$ (upward when $\rho\_{R,Y} > 0$), while household clustering and unequal sampling weights can push joint $\mathrm{DEFF}$ above $1$ (as under positively correlated neighborhood shocks or unequal independent weights; negative intra-cluster correlation can pull it into $(0, 1)$ or to singular $\mathrm{DEFF} = 0$, where $n/\mathrm{DEFF}$ is undefined; [Appendix A](appendix-a-mathematics.md)).
- **Operational Action ($A\_t$) vs. Constitutional Rules:** Each shift chooses physical capacity $C\_t$, idle buffer $B\_t$, active leverage $f\_t$, and sampling effort, and states a nonnegative demand interval $[L\_t^{\mathrm{dem}}, U\_t^{\mathrm{dem}}]$ stamped with **Evidential Weight $V \in [0, 1]$** (distinct from Vital Margin $S\_{\mathrm{vital}}$). Where $\rho\_{R,Y}$ is defined, the archive pairs a sensitivity bound $\bar{\rho} \ge |\rho\_{R,Y}|$; undefined cases route separately (empty archive to missing-data quarantine or support-only bounds; unweighted full census to zero selection error; only independently verified roster-wide constant need qualifies as constant). Combining variance-effective count $n\_{\mathrm{eff}}^{\mathrm{var}}$ (for positive finite $\mathrm{DEFF} \in (0, \infty)$) with warranted coverage $f = n/N \in (0, 1)$ and $\bar{\rho}$ (or weighted $f\_w = f/\mathrm{DEFF}\_{\mathrm{Kish}}$ and $\bar{\rho}\_w \ge |\rho\_{\tilde{R},Y}|$) yields bias-adjusted count $n\_{\mathrm{eff}}(\bar{\rho})$ ([Chapter 45](45-world-to-archive-big-data-paradox.md)), while full censuses with $\mathrm{CV}\_n(w) > 0$ retain weighting error whenever $\rho\_{w,Y} \ne 0$.
- **External Constitutional Safeguards:** Proxy incentive pressure ($\beta\_{\mathrm{proxy}}$), rank discounting of alarms ($\delta\_{\mathrm{status}}$), and sporadic operational checks (Beer's System $3^\ast$, written $S3^\ast$; Beer 1979) sit above shift-level management alongside direct algedonic distress alerts (Beer 1972). Rules enforced only by the manager's own preference fail whenever stripping margins looks profitable.

### 1.1.1 State-Space Dynamics of the Triadic Mediation Loop

Operationally, each shift steps cleanly through one causal order: the archive filters today's demand into ledger $O\_t$, the agent clears refusal gates and pre-action seals before issuing operational action $A\_t$, and only then do world demand, physical stock, and staff fatigue advance to step $t+1$ (so $t$ marks the active decision turn while $\tau \ge t+1$ marks subsequent shifts):

1. **Selective Archive Filtering:** $O\_t \sim \mathcal{M}(\mathbf{Y}\_t, \mathbf{I}\_t^{\mathrm{rec}})$, stamped with bitemporal observation and revision timestamps. Whenever finite-population correlation $\rho\_{R,Y} < 0$, the recorded average $\bar{O}\_t$ stays pushed below true average $\bar{Y}\_t$ (whereas $\rho\_{R,Y} > 0$ pushes it above).
2. **Constitutional Gate and Action Selection:** $A\_t$ passes through Steps 1 to 4 refusal/halt/quarantine precedence and the exact-candidate pre-action seal ([Chapter 41](41-the-triad-and-the-minimum.md) §5) before touching capacity $C\_t$, buffer $B\_t$, or leverage $f\_t$.
3. **Latent World Transition:** $\mathbf{Y}\_{t+1} \sim \mathcal{T}(\mathbf{Y}\_t, A\_t, \boldsymbol{\omega}\_t)$. Exogenous cluster shocks $\boldsymbol{\omega}\_t \sim \mathcal{D}\_{\mathrm{shock}}$ combine with performative changes triggered by past rules and scorecards ($\beta\_{\mathrm{proxy}}$).
4. **Vital Reserve Evolution:** Signed closing balance updates as $R\_{t+1}^{\mathrm{bal}} = R\_t + \Delta R\_t(A\_t, S\_t)$, usable stock as $R\_{t+1} = \max(0,\mkern3mu R\_{t+1}^{\mathrm{bal}})$ while $\mathrm{ruined}\_t = 0$ (and $0$ once ruined), and $\mathrm{ruined}\_{t+1} = 1$ latches whenever $\mathrm{ruined}\_t = 1$ or $R\_{t+1}^{\mathrm{bal}} \le 0$ (starting from $R\_0 > 0, \mathrm{ruined}\_0 = 0$). Net change $\Delta R\_t$ balances resupply and routine upkeep against spot-supply or congestion charges; in Section 1.4's reserve-unit accounting, unit unmet-demand charge $e > 0$ debits $e(S\_t - C\_t)\_+$ plus carrying charges ($e = 1$ gives 1-for-1 unit drawdown). Once $R\_{t+1}^{\mathrm{bal}} \le 0$, $\mathrm{ruined}\_{t+1} = 1$ latches, $R\_{t+1} = 0$ permanently, and $C\_\tau = 0$ for all $\tau > t$.
5. **Caregiver Allostatic Wear Accumulation:** Starting from zero wear ($W\_{\mathrm{allostatic}, 0} = 0$), shift workload $\Delta W\_{\mathrm{load}, t} \ge 0$ and recovery rest $\Delta W\_{\mathrm{rest}, t} \ge 0$ update chronic caregiver fatigue (Sterling & Eyer 1988; McEwen 1998):
   $$W\_{\mathrm{allostatic}, t+1} = \max\bigl(0,\mkern3mu W\_{\mathrm{allostatic}, t} + \Delta W\_{\mathrm{load}, t} - \Delta W\_{\mathrm{rest}, t}\bigr).$$
   Caregiver wear tracks exhausted staff capacity in raw fatigue units before triad scaling, separate from storehouse shelves $R\_t$. Even if storehouse accounts look balanced, rising fatigue shrinks caregiver endurance $S\_{\mathrm{vital}, t}^{\mathrm{care}} = \max(0,\mkern3mu R\_0^{\mathrm{care}} - W\_{\mathrm{allostatic}, t})$ below endurance ceiling $R\_0^{\mathrm{care}} > 0$. Without rest ($\Delta W\_{\mathrm{rest}, t} = 0$, $\psi\_t := \Delta W\_{\mathrm{load}, t}$), fatigue stacks linearly as $W\_{\mathrm{allostatic}, t} = \sum\_{s=0}^{t-1} \psi\_s$ for $t \ge 1$, requiring positive slack across shifts to unwind.

### 1.1.2 Symmetric Convex Loss vs. Unilateral Infinite Absorbing Ruin

Why do standard formulas treat shortages so lightly? Textbook reinforcement learning and statistics typically score errors with symmetric or unconstrained convex losses, such as squared error $\mathcal{L}\_{\mathrm{sym}}$ or absolute error $\mathcal{L}\_{\mathrm{lin}}$ between capacity $C\_t$ and demand $S\_t$:
$$\mathcal{L}\_{\mathrm{sym}}(C\_t, S\_t) = \frac{1}{2}(C\_t - S\_t)^2 \quad \text{or} \quad \mathcal{L}\_{\mathrm{lin}}(C\_t, S\_t) = |C\_t - S\_t|$$

Both formulas treat running short ($C\_t < S\_t$) and holding spare supplies ($C\_t > S\_t$) as ordinary finite bills: if tomorrow's shift earns back today's deficit, the average looks fine.

Real communities hit a one-way wall at zero. For an unruined step ($\mathrm{ruined}\_t = 0$) while signed closing trial balance stays strictly positive ($R\_{t+1}^{\mathrm{bal}} > 0$), unmet demand pays a finite convex, non-decreasing shortfall penalty $\phi\bigl((S\_t - C\_t)\_+\bigr)$. Once signed closing balance reaches or falls below zero ($R\_{t+1}^{\mathrm{bal}} \le 0$, latching $\mathrm{ruined}\_{t+1} = 1$ across the **absorbing ruin half-line**, and retaining $+\infty$ once already ruined), vital loss jumps to infinity:
$$\mathcal{L}\_{\mathrm{vital}}(R\_{t+1}^{\mathrm{bal}}, \mathrm{ruined}\_t, C\_t, S\_t) = \begin{cases} \phi\bigl((S\_t - C\_t)\_+\bigr) & \text{if } R\_{t+1}^{\mathrm{bal}} > 0 \text{ and } \mathrm{ruined}\_t = 0 \\\\ +\infty & \text{if } R\_{t+1}^{\mathrm{bal}} \le 0 \text{ or } \mathrm{ruined}\_t = 1 \end{cases}$$

Hitting zero is not a steep fee; it latches $\mathrm{ruined}\_{t+1} = 1$ and closes every future shift ($C\_\tau = 0$ for all $\tau > t$). No promise of calmer shifts next month can reopen a clinic that shut down today, so trimming buffers down to an underestimated recorded average leaves the reserve exposed whenever an unbuffered shock hits or exceeds remaining stock.

Setting $\mathcal{L}\_{\mathrm{vital}} = +\infty$ on $R\_{t+1}^{\mathrm{bal}} \le 0$ **causes** unweighted expected-loss paralysis whenever every candidate whose conditional net drawdown $D\_t$ has $P(D\_t \ge R\_t \mid \mathcal{I}\_t, A\_t) > 0$ ties at $+\infty$. Recalling Harsanyi's (1975) critique of unconditional maximin paralysis, we use a two-stage screen: first, require the per-step conditional ceiling $P(R\_{t+1}^{\mathrm{bal}} \le 0 \mid \mathcal{I}\_t, A\_t) \le \varepsilon\_{\mathrm{ruin}} \in (0, 1)$ (distinct from multi-step survival; uninstantiated and linked to clocks in [Chapter 47](47-irreversible-time-vital-margin.md), routing missing warrants or empty feasible sets to `Regime III-B` halt or `Regime III-A` quarantine). Second, among admissible choices, minimize conditional survivor loss $\mathbb{E}[\phi((S\_t - C\_t)\_+) \mid R\_{t+1}^{\mathrm{bal}} > 0, \mathcal{I}\_t, A\_t]$ where finite: under no-resupply unit-debit drawdown ($e = 1$) at fixed current stock $R\_t > 0$, survival forces $(S\_t - C\_t)\_+ < R\_t$ and bounds non-decreasing $\phi$ by $\phi(R\_t)$ even under infinite unconditional demand mean, while general channels require finite conditional expectation ([Chapter 46](46-non-identical-asymmetry-heavy-tails.md)).

---

## 1.2 Why the Point Optimizer Collapses

The rule every manager reaches for first plugs the recorded average into an optimizer and trims everything else as waste. Its arithmetic works cleanly, yet it fails at every link of the loop:

- **Epistemic blindness:** It assumes every household had an equal chance of appearing in the notebook independently, ignoring selective recording ($\rho\_{R,Y} \ne 0$; Meng 2018) and cluster correlation (Kish 1965; Moulton 1986).
- **Vital over-commitment:** It sizes capacity around that biased average and bets a full unshrunk Kelly fraction as if sample means had zero estimation error (Kelly 1956), rather than applying variance-based Kelly shrinkage (Baker & McHale 2013) or design-deflated survey counts.
- **Governance capture:** It pushes high-powered proxy quotas ($\beta\_{\mathrm{proxy}} \to 1$) that strip unmeasured care (Holmström & Milgrom 1991; Holmström 2016) and lets hierarchy discount frontline distress signals ($\delta\_{\mathrm{status}} > 0$; Beer 1972; Beer 1979).

Instead of breaking just one safeguard, that bundle breaks all three margins together: selective missingness enters at the archive ($S\_{\mathrm{epi}}$), under-sizes physical reserves against tail overload ($S\_{\mathrm{vital}}$), and silences frontline warnings ($S\_{\mathrm{gov}}$), leaving the run structurally exposed to crossing the zero barrier with no second chance to learn (even if a benign short realization happens not to trip it).

---

## 1.3 The Naive Rule Against the Triadic Agent

To see the split in concrete terms, run both policies under the exact same sequence of exogenous shocks $\boldsymbol{\omega}\_t$ (letting performative rules and proxy feedback shape realized shift demand $S\_t$ differently along each branch). They diverge in three steps: first on whether the archive interval covers real need, next on how much harm piles up, and finally on whether the reserve survives.

### Where the naive interval fails

When neighboring houses share the same clinic or crisis, two questionnaires from the same block carry less new information than two scattered across town, so naive formulas pretend the sample is much bigger than it is. A textbook confidence interval centered on the observed mean $\bar{O}\_t$ fails twice over. First, selective omission ($\rho\_{R,Y} < 0$, or upward shift when $\rho\_{R,Y} > 0$) moves the center off true demand. Second, whenever the joint weighting-and-clustering variance ratio exceeds $1$ ($\mathrm{DEFF} > 1$, as in an equal-variance independent unequal-weight benchmark or a shared-outage apartment building whose positively correlated households carry equal or aligned weights), textbook error bars look falsely narrow (whereas negative intra-cluster correlation can offset unequal weights and pull the joint design effect into $(0, 1)$ or to the singular boundary $\mathrm{DEFF} = 0$ where $n/\mathrm{DEFF}$ is undefined, per [Chapter 45](45-world-to-archive-big-data-paradox.md) and [Appendix A](appendix-a-mathematics.md)). Pouring more rows through the same biased funnel only builds tighter certainty around the wrong number, leaving the reserve exposed to absorbing ruin whenever a surge pulls $R\_{t+1}^{\mathrm{bal}} \le 0$ ($\mathrm{ruined}\_{t+1} = 1$) and locks $C\_\tau = 0$ for $\tau > t$, even if a lucky short realized run happens to stay above zero.

### How the intact triadic agent `(1, 1, 1)` answers

Adjusting a shaky witness count before betting the clinic's last crate of supplies starts by counting how many independent voices really spoke, then building wide safety margins around the gap you could not inspect ([Chapter 06](06-who-is-missing-from-the-table.md); [Chapter 35](35-inference-and-evidence.md) §4). On one concrete Friday shift, before touching any formula, peripheral blocks send sparse or missing clinic slips because floodwater closed their side roads, while repeated entries arrive from one crowded apartment building whose households share the same outage. Instead of trusting that raw average as the whole town, you treat those clustered entries as partially correlated witnesses, construct a shift demand interval $[L\_t^{\mathrm{dem}}, U\_t^{\mathrm{dem}}]$ sized against warranted need bounds, set tentative capacity and buffer above expected load, and still check safety clocks and vital floors before dispatching supplies. On every live shift, the intact triadic policy `(1, 1, 1)` operationalizes that sequence across all three safeguards:

- **Epistemic Margin ($S\_{\mathrm{epi}}$):** Instead of guessing a point mean, it uses Manski's (1989, 2003, 2026) partial-identification bounds $[L\_t^{\mathrm{dem}}, U\_t^{\mathrm{dem}}]$, pairs $|\rho\_{R,Y}| \le \bar{\rho}$ where defined (routing empty/constant cases separately), and for positive finite $\mathrm{DEFF} \in (0, \infty)$ computes variance-effective count $n\_{\mathrm{eff}}^{\mathrm{var}} = n/\mathrm{DEFF}$ (distinct from bias-adjusted $n\_{\mathrm{eff}}(\bar{\rho})$; singular $\mathrm{DEFF} = 0$ or undefined comparator variance routes separately rather than entering Kelly shrinkage, per [Appendix A](appendix-a-mathematics.md)).
- **Vital Margin ($S\_{\mathrm{vital}}$):** It prices convex shortages, holds utilization below Kingman's queue wall where independent finite-variance renewal hypotheses hold, and routes heavy-tailed ($\alpha \le 2$), infinite-mean, or dependent surges through separately warranted reserve, ruin-probability, and clock feasibility (`Regime III-B` or `III-A` if warrants fail, Section 1.1.2). Parameter-uncertainty Kelly shrinkage (motivated by Baker & McHale 2013) applies **only** when finite positive unit-period return variance, a warranted return-drift variance-effective count (never substituting demand-archive $n\_{\mathrm{eff}}^{\mathrm{var}}$ without warrant), and the online admissibility gates of [Chapter 47](47-irreversible-time-vital-margin.md) §6.1.2 hold; otherwise leverage truncates to zero, guarding **the Canguilhem-Holling resilience-basin analogy** (Canguilhem 1943/1966; Holling 1973).
- **Institutional Governance ($S\_{\mathrm{gov}}$):** It locks constitutional checks above shift discretion, keeps proxy quotas low-powered (Holmström 2016), keeps the algedonic urgency channel open ($\delta\_{\mathrm{status}} = 0$; Beer 1972), and pairs it with Beer's sporadic operational audit ($S3^\ast$; Beer 1979).

A bounded $|\rho\_{R,Y}| \le \bar{\rho}$ and replenishment headroom do **not** yield finite demand-interval coverage when missing strata have unbounded need. Keep two coverage notions separate ([Chapter 35](35-inference-and-evidence.md) §4): deterministic shift enclosure bounds each missing household inside $[a, b]$ ($0 \le a \le b$), giving $\text{observed sum} + [ma, mb]$ over $m$ missing households; statistical confidence intervals instead give repeated-use coverage under stated sampling assumptions. Conditional on justified warrants and demand staying inside buffered replenishment headroom, `(1, 1, 1)` keeps usable stock positive, while realized coverage and harm versus `(0, 0, 0)` remain empirical outcomes, and any candidate with $P(D\_t \ge R\_t \mid \mathcal{I}\_t, A\_t) > 0$ retains positive tail-ruin risk.

### Syntax checks, refusal order, and interpersonal scale

Before comparing numbers, malformed records and missing or late clocks must never be averaged away. Every live shift runs the strict four-step refusal gate from [Chapter 41](41-the-triad-and-the-minimum.md) §5 in fixed priority order:

1. **Clocks and tamper gates (Step 1):** Latched halts, clock tampering, or active alarm corruption trigger immediate `Regime III-B` halt (Step 1a); missing, expired, uncalibrated, negative, or non-finite clocks without a halt trigger force `Regime III-A` quarantine (Step 1b); fresh valid calibrated clocks evaluate survival against recovery latency in strict order (Step 1c), separating time clearance from custody seals and applying Brake 3's non-renewable sunset, pre-authorized defensive fast-path window, lower-boundary halt, and hysteresis deadband strictly as defined in [Chapter 50](50-methodological-families-reflexivity.md) §9.3.3.
2. **Guard slots and floor restoration (Step 2):** Any unsealed guard slot or open `T1` reopening forces `Regime III-A`; independently, any breached vital or governance floor triggers strictly inward, non-exporting restoration even when all seven slots are sealed.
3. **Syntax validation and non-authorizing branch naming (Step 3):** **Step 3a** rejects missing, non-finite, negative ($L\_t^{\mathrm{dem}} < 0$), or inverted $[L\_t^{\mathrm{dem}}, U\_t^{\mathrm{dem}}]$ bounds (`Unparsable` / `Regime III-A`; $0 \le L\_t^{\mathrm{dem}} = U\_t^{\mathrm{dem}}$ passes locally) alongside [Chapter 41](41-the-triad-and-the-minimum.md) §5's domain checks: $0 \le p\_{L,t} \le p\_{U,t} \le 1$, finite $C > 0$ and $L\_{\mathrm{affected}} > 0$, mitigation $\eta\_{\mathrm{mit}} \in [0, 1]$ ($\eta\_{\mathrm{mit}} = 0$ gives $[L\_t, U\_t] = [0, 0]$ without division), and material validity. Only after Step 3a passes does **Step 3b** compare avoidable loss $[L\_t, U\_t]$ against $C$ (distinct from demand $[L\_t^{\mathrm{dem}}, U\_t^{\mathrm{dem}}]$ vs. capacity $C\_t$), name the candidate branch, recipients, and horizon, and enforce lethal-abstention and infeasible-probe refusals; neither Step 3b nor parallel lethal-omission escalation grants launch authority or bypasses Step 4 or `Regime III-B` preemption.
4. **Exact pre-action basin seal (Step 4):** Independent external custody must hold a fresh seal matching that exact candidate, corridor, pre-verified recipient coverage (open to pre-seal challenge without feeding realized $\Theta\_{\mathrm{basin}}$ live), and horizon; missing, expired, altered, or mismatched seals default to `Regime III-A` (`Regime III-B` only on independent Step 1 halt/tamper/alarm triggers).

At the interpersonal two-person scale, policing how a speaker may express honest warnings commits the same mistake: it shuts openness ($S\_{\mathrm{epi}}$), drains mutual endurance ($S\_{\mathrm{vital}}$), and overflows the listener's reception perimeter ($\Theta\_{\mathrm{basin}}$).

### Coverage does not order harm

Catching true demand inside an interval ($S\_t \in [L\_t^{\mathrm{dem}}, U\_t^{\mathrm{dem}}]$) or serving many shifts ($s \in (0, 1]$) still does not tell you which policy caused less total harm. A clinic manager under proxy pressure can serve nearly every routine visit while causing severe unmeasured harm in neglected emergencies. Internal survival depends on terminal reserve and ruin step, while true community survival also requires keeping external reception perimeters ($\Theta\_{\mathrm{basin}}$) unharmed.

In textbook Reinforcement Learning (Sutton & Barto 2018), only $\gamma = 0$ is strictly myopic, whereas $\gamma \in (0, 1]$ values future returns. Yet even as $\gamma \to 1$, the naive optimizer remains structurally exposed to catastrophic failure under [Chapter 41](41-the-triad-and-the-minimum.md) §3's failure configurations whenever it ignores distorted archives, absorbing zero barriers ($R\_{t+1}^{\mathrm{bal}} \le 0$), proxy gaming, and externalized perimeter damage, even if an unusually mild finite realized run happens to stay above zero.

Simple algebra shows why served-shift percentages mislead. Compare two policies over an integer horizon $T \ge 1$ with integer served counts $k\_A = s\_A T, k\_B = s\_B T \in \lbrace 1, \dots, T \rbrace$ (served fractions $s\_A, s\_B \in (0, 1]$; zero served count $k\_i = 0$ leaves harm per served shift undefined) and fixed positive total harms $H\_A, H\_B > 0$. Harm per served shift is $H / (sT)$. The ratio of harm per served shift is $(H\_A / H\_B)(s\_B / s\_A) = (H\_A / H\_B)(k\_B / k\_A)$. On any single fixed $T$, that ratio cannot exceed $T(H\_A / H\_B)$ because $k\_A \ge 1$; yet as the horizon grows ($T \to \infty$, with $s\_A \to 0^+$ at fixed positive harms $H\_A, H\_B$ and $s\_B$ bounded away from zero, or more generally whenever $k\_B/k\_A = s\_B/s\_A \to \infty$ at fixed positive $H\_A/H\_B$), the ratio grows without bound, and even at fixed $T$, policies with equal or larger served shares can still inflict strictly larger total harm $H$.

### When idle survival buffers can be dropped

Precautionary physical slack is mandatory whenever ruin is reachable or harm can spill across community borders. Even more strictly, before **any** candidate action proceeds (including admissible abstention `I-B` or a reversible test probe), independent external custodians must hold a fresh exact-match seal covering that specific candidate, its corridor, affected recipients, and time horizon verifying zero harm export across external perimeters (while realized $\Theta\_{\mathrm{basin}}$ is audited only *ex post*).

Under that universal exact pre-action non-export seal, and with $S\_{\mathrm{epi}}$ and $S\_{\mathrm{gov}}$ safeguards still active, dropping idle physical buffer $B\_t$ is permissible **only** when four independent conditions all hold: actions are strictly reversible, hard budget constraints exclude implicit bailouts (`soft budget constraint`, Kornai 1986), absorbing ruin is independently unreachable across the entire horizon on the **proposed bufferless trajectory itself**, and attested planned cumulative buffer carrying costs strictly exceed avoided reversible shortfall costs (equal planned drain does not authorize cutting slack, and Reflexive Brake 2 remains an *ex-post* audit rather than a cutting quota). Linear reversible shortfall cost by itself still favors holding $B\_t$ whenever cumulative carrying charges sit strictly below avoided shortfall across the horizon (derived in Section 1.4); whenever that strict cost excess, pre-sealed non-export, unreachable ruin on the proposed bufferless path, or reversibility is absent, dropping slack fails and default precautionary buffers stay mandatory.

### Risk families, not a scalar ladder

Policies in this setting do not sort onto a smooth scalar ladder; structurally they separate into distinct risk regimes, even though a shift's guard configuration is distinct from its realized trajectory outcome (bounded finite runs under mild realized shocks, such as $T = 1$ with realized drawdown below $R\_0$, can survive by luck without disproving exposure) and separate from external $\Theta\_{\mathrm{basin}}$ harm. Under the exposure conditions and external falsifiers of [Chapter 41](41-the-triad-and-the-minimum.md) §3, intact `(1, 1, 1)` runs staying inside replenishment headroom and verified perimeters finish with positive usable stock and zero ruin, whereas dropping any single axis exposes the run to the corresponding collapse mechanism from [Chapter 41](41-the-triad-and-the-minimum.md): `(0, 1, 1)` sizes stock to false certainty and fails when unmodeled demand exceeds slack, `(1, 0, 1)` hits absorbing ruin when buffers fail, and `(1, 1, 0)` strips common reserves or shifts harm onto neighbors. Averaging harm across surviving and ruined runs mixes incomparable regimes.

That structural split motivates the three institutional archetypes (`(0, 0, 0)`, `(1, 1, 0)`, `(1, 1, 1)`), echoing Ostrom's (2010) polycentric governance question of whether shared rules hold above self-interested actors:

- **`(0, 0, 0)` (Naive optimizer):** myopic lean extraction over shared reserves.
- **`(1, 1, 0)` (Sovereign capture):** limited-liability opportunism weaponizing doubt to privatize gains while holding data and spare stock.
- **`(1, 1, 1)` (Polycentric commons):** self-governance keeping shared buffers inside biophysical limits (Ostrom 2010; Holling 1973), audited *ex post* by $\mathcal{D}\_{\mathrm{diag}}$ within Chapter 41's surviving, later-ruin, and first-step-ruin regimes without target or proxy gaming.

### What a trajectory shows that a summary cannot

Inside the storehouse ledger, two facts settle physical survival: ending reserve and ruin step (an empty ruin step signals horizon survival, whereas any populated ruin step closes the run regardless of nominal balances; true community survival also keeps $\Theta\_{\mathrm{basin}}$ intact). Because summary averages hide ruin and externalized harm, Part IV evaluates full trajectories rather than printed aggregate scores.

---

## 1.4 The barrier at both ends, and the buffer that is the drain

### Two limits of the same balance equation

Both waiting lines and physical reserves follow simple balance rules whose danger hides right near the boundary.

First, look at the **queue boundary**. Under any independent stationary finite-second-moment renewal ($GI/G/1$) arrival and service model ($\lambda > 0$, $\sigma\_a^2, \sigma\_s^2 < \infty$, $c\_a^2, c\_s^2 < \infty$ with $c\_a^2 + c\_s^2 > 0$, $C\_t > 0$, covering light-tailed laws and Pareto $\alpha > 2$, while Pareto $1 < \alpha \le 2$ breaks finite variance and $\alpha \le 1$ loses finite mean) with matching units so $\rho\_t = \mathbb{E}[S\_t]/C\_t \in (0, 1)$ measures positive subcritical utilization (setting $\rho\_t = 0$ aside; distinct from $\rho\_{R,Y}$), keep two results separate ([Appendix D](appendix-d-claim-ledger.md)): Kingman's (1962) **stationary upper bound** bounds any single fixed queue's mean wait above by $\lambda(\sigma\_a^2 + \sigma\_s^2)/\bigl[2(1 - \rho\_t)\bigr]$, whereas Kingman's (1961) **heavy-traffic asymptotic** requires regular-family hypotheses as $\rho\_t \to 1^-$ (vanishing mean gap in fixed time units, positive finite limiting mean interarrival time and variance, and uniformly integrable squared increments, blocking rare huge idle gaps whose variance stays positive while waiting drops to zero) to scale mean wait with $W(\rho\_t) = \rho\_t / (1 - \rho\_t)$ times a service-time and variability prefactor (distinct from caregiver wear $W\_{\mathrm{allostatic}, t}$). On $W(\rho\_t)$ itself, comparing buffered slack $s\_{\mathrm{buf}} = 1 - \rho\_{\mathrm{buf}}$ against lean slack $s\_{\mathrm{lean}} = 1 - \rho\_{\mathrm{lean}}$ ($0 < s\_{\mathrm{lean}} \ll s\_{\mathrm{buf}} < 1$), $W(\rho\_t) < 1$ for $\rho\_t < 1/2$, while as $s\_{\mathrm{lean}} \to 0^+$, $\lim\_{\rho\_t \to 1^-} W(\rho\_t) = \infty$, $W'(\rho\_t) = (1 - \rho\_t)^{-2}$, and $W(\rho\_{\mathrm{lean}})/W(\rho\_{\mathrm{buf}}) = (\rho\_{\mathrm{lean}}/\rho\_{\mathrm{buf}})(s\_{\mathrm{buf}}/s\_{\mathrm{lean}}) \to \infty$.

Second, look at the **reserve boundary**. Index completed shifts by $r = 1, 2, \dots$ (corresponding to zero-based decision turns $t = r - 1$). From positive starting stock $R\_0 > 0$ ($\mathrm{ruined}\_0 = 0$), a steady net debit $d > 0$ per shift drops signed closing trial balance to or below zero ($R\_r^{\mathrm{bal}} = R\_0 - r\mkern3mu d \le 0$) on completed shift $r\_{\mathrm{ruin}} = \lceil R\_0 / d \rceil$ (zero-based decision turn $t\_{\mathrm{ruin}} = r\_{\mathrm{ruin}} - 1$). At that point usable physical stock latches permanently at $R\_{r\_{\mathrm{ruin}}} = \max(0,\mkern3mu R\_{r\_{\mathrm{ruin}}}^{\mathrm{bal}}) = 0$ (remaining $0$ even when $R\_{r\_{\mathrm{ruin}}}^{\mathrm{bal}} < 0$), $\mathrm{ruined}\_{r\_{\mathrm{ruin}}} = 1$ locks, and capacity shuts to $C\_\tau = 0$ for all subsequent zero-based action indices $\tau \ge r\_{\mathrm{ruin}}$ (equivalently $\tau > t\_{\mathrm{ruin}}$). Runway thus grows linearly with initial stock $R\_0$ and shrinks inversely with debit $d$.

### The regime where the buffer is the drain

Spare capacity is not always free. Refrigerated vaccines expire and standby hospital beds cost rent every shift, so holding too much idle buffer $B$ can drain the reserve before a surge even arrives.

Take a clean single-horizon, no-replenishment reserve-unit model starting from usable stock $R\_0 > 0$ across $T \ge 1$ completed shifts (omitting stochastic arrival dynamics). Demand sits at calm baseline $\bar{S}$ for $T - 1$ shifts and hits one surge $\bar{S} + \Delta$ ($\Delta > 0$) on the $T$-th completed shift (zero-based decision turn $T - 1$). Define $e > 0$ as **reserve units debited per unit of unmet demand** (reducing to 1-for-1 unit demand drawdown specifically when $e = 1$, and distinct from Euler's number $\exp(1)$ and Chapter 43/44's $e$-values) and $h > 0$ in matching **reserve units debited per idle capacity unit per shift**, so both shortfall debits and carrying debits sit on the common stock scale of $R\_0$. Compare planned cumulative reserve debit under two rules:

- **Lean rule ($C\_{\mathrm{lean}} = \bar{S}$):** Pays zero carrying debit on calm shifts and debits $e\Delta$ reserve units on the surge, keeping $R\_T^{\mathrm{bal}} > 0$ if and only if $R\_0 > e\Delta$.
- **Precautionary rule ($C\_{\mathrm{prec}} = \bar{S} + B$, $B > 0$):** On calm shifts it incurs planned carrying debit $hB$ reserve units every shift. Even with no surge at all, carrying debits pull signed closing balance to zero or negative ($R\_r^{\mathrm{bal}} \le 0$) at completed shift $r\_{\mathrm{ruin}} = \lceil R\_0 / (hB) \rceil$ (so pure carrying debit already absorbs the reserve before the shift-$T$ surge arrives whenever $(T - 1)hB \ge R\_0$, latching $\mathrm{ruined} = 1$ and cutting off later realized spend).

Comparing planned cumulative reserve debit across all $T$ shifts if the surge lands splits cleanly into two cases by buffer size $B$ versus surge $\Delta$:

- When $0 < B \le \Delta$ and carrying charges apply only to unused buffer ($B$ on $T - 1$ calm shifts and $0$ during the surge), planned cumulative debit is $(T - 1)hB + e(\Delta - B)$, which exceeds the lean rule's $e\Delta$ once $(T - 1)h > e$ (requiring $T \ge 2$; or $Th > e$ if all $B$ is charged across all $T$ shifts). Conversely, if $(T - 1)h < e$ (which at $T = 1$ holds for every $h > 0$ under idle-only charging, while exact equality $(T - 1)h = e$ is a tie that does not authorize dropping slack), holding $B$ lowers planned cumulative debit rather than wasting stock.
- When $B \ge \Delta$ and carrying charges apply only to idle buffer, planned cumulative debit is $(T - 1)hB + h(B - \Delta) = ThB - h\Delta$, which crosses $e\Delta$ at $ThB > (e + h)\Delta$ (or $ThB > e\Delta$ when all $B$ is charged every shift).

Whenever planned cumulative holding charges outweigh the shortage debit a buffer prevents, the buffer itself turns into a leak. While the baseline reserve equation leaves marginal idle charges out, perishable or leased stock invokes Reflexive Brake 2's *ex-post* hoarding audit without turning Brake 2 into a cutting quota.

### When the horizon outlives the decider

The zero-barrier warning breaks when a manager leaves before the damage lands. If tenure $T\_{\mathrm{episode}}$ is much shorter than physical recovery time ($0 < T\_{\mathrm{episode}} \ll \mathrm{TTR}\_{\mathrm{recovery}}$, both measured in shift units, as in slow groundwater depletion), running down reserves looks profitable on the departing manager's watch.

Preventing that handoff trap extends the evaluation horizon to $T = \lceil \max\bigl(T\_{\mathrm{episode}},\mkern3mu \mathrm{TTR}\_{\mathrm{recovery}}\bigr) \rceil$ (which aligns the horizon ceiling in integer shifts even when tenure is fractional, without by itself proving adequate recovery coverage), paired with within-window vital availability (not just terminal-shift restocking), consolidated unencumbered terminal reserve floors blocking subsidiary offloading or double-counting across parent and subcontractor ledgers, continuation constraints, and pre-outcome commitments that outlive one tenure. Because cryptographic seals authenticate chronology only from write-time onward without blocking pre-seal omissions, constitutional rules above the single unit, clawback escrow bound to the physical obligation rather than a manager or legal entity and unlocked only after externally verified material recovery across the full perimeter with zero unresolved receptor contestation, and pre-outcome window/perimeter locks protecting affected-party standing and external falsifiers ($F\_1$ through $F\_5$) over $\Theta\_{\mathrm{basin}}$ anchor an architecture motivated by Ostrom's (2010) polycentric monitoring and graduated sanctions (while heeding her caution that heavy-handed top-down bans can crowd out local stewardship). Without cross-tenure liability, short-horizon optimization systematically underprices institutional ruin.

> **Where the model breaks in practice (Domain boundary):** Precautionary reserve rules fail at both ends: on strictly reversible hard-budget systems with unreachable absorbing ruin on the proposed bufferless trajectory and an exact pre-action non-export seal, idle buffer $B\_t$ is waste once attested carrying drain strictly exceeds avoided reversible shortfall (linear shortfall still favors holding $B$ on $0 < B \le \Delta$ when $(T - 1)h < e$ under idle-only charging; ties do not authorize cutting). Conversely, carrying drain $h$ turns perishable or leased stock into a leak once $(T - 1)h > e$ ($0 < B \le \Delta$, $T \ge 2$) or $ThB > (e + h)\Delta$ ($B \ge \Delta$) under idle-only charging (or $Th > e$ / $ThB > e\Delta$ if all $B$ is charged each shift). Short tenures ($T\_{\mathrm{episode}} \ll \mathrm{TTR}\_{\mathrm{recovery}}$) break single-term accounting by exporting depletion onto future stewards.

Walk a shift of your own through both ends of that balance:

> **Practice audit (no answer key):** Pick one shift you oversee where capacity sits close to the average ($P\_1$): list which vulnerable households stay missing or delayed in the log ($P\_2$), test whether holding spare stock carries per-shift decay or lease cost $h$ against shortage cost $e$, and name the constitutional floor or affected-party standing that still binds if leadership's tenure $T\_{\mathrm{episode}}$ ends before recovery time $\mathrm{TTR}\_{\mathrm{recovery}}$ ($P\_3$).

### Technical boundary reference

*Concise symbol concordance and exact hypotheses for Sections 1.1 to 1.4; skip directly to the Bridge for the main track.*

#### Symbol concordance (§1.1 to §1.4, Refs A to C)

| Symbol | Role | Collision boundary |
| :--- | :--- | :--- |
| $R\_t, R\_{t+1}^{\mathrm{bal}}, \mathrm{ruined}\_t, R\_0, R\_0^{\mathrm{care}}, R$ | Usable stock $\ge 0$, signed closing balance, ruin flag $\in \lbrace 0, 1\rbrace$, initial stock, endurance ceiling, Meng indicator $\in \lbrace 0, 1\rbrace$ | $R\_{t+1}^{\mathrm{bal}} \le 0$ latches $\mathrm{ruined}\_{t+1}=1, R\_{t+1}=0, C\_\tau=0$ ($\tau > t$); distinct from $R\_0^{\mathrm{care}} > 0$ and $R$ |
| $S\_a, S\_t, S\_{\mathrm{vital}, t}^{\mathrm{care}}, S3^\ast, \bar{S}$ | Triad axes ($a \in \lbrace\mathrm{epi}, \mathrm{vital}, \mathrm{gov}\rbrace$), shift demand, caregiver endurance, Beer spot audit (Beer 1979), calm baseline | Axes $S\_a \in [0, 1]$ distinct from raw demand $S\_t$, endurance, baseline, and $S3^\ast$ (itself distinct from Beer 1972 algedonic channel) |
| $\rho\_{R,Y}, \bar{\rho}, \rho\_t, \alpha$ | Recording-need correlation, bound $\ge \lvert\rho\_{R,Y}\rvert$, queue load $\mathbb{E}[S\_t]/C\_t$, Pareto tail exponent | $\rho\_{R,Y}$ (undefined if empty/constant) vs. $GI/G/1$ load $\rho\_t \in (0, 1)$; $\alpha$ applies to Pareto specialization only |
| $\beta\_{\mathrm{proxy}}, \delta\_{\mathrm{status}}, V$ | Proxy pressure, alarm rank discount, Evidential Weight $\in [0, 1]$ | $\delta\_{\mathrm{status}} = 0$ on alarm standing; $V$ distinct from Vital Margin $S\_{\mathrm{vital}}$ |
| $W\_{\mathrm{allostatic}, t}, W(\rho\_t)$ | Caregiver fatigue, Kingman multiplier $\rho\_t/(1-\rho\_t)$ | Raw fatigue vs. dimensionless heavy-traffic multiplier |
| $C\_t, C\_{\mathrm{lean}}, C\_{\mathrm{prec}}, B\_t, B, f\_t$ | Live/rule capacities, idle buffers, active leverage | Distinct from Ch. 44 action cost $C$ and sampling fraction $f = n/N$ |
| $\mathbf{I}\_t^{\mathrm{rec}}, \mathcal{I}\_t, \mathcal{M}, [L\_t^{\mathrm{dem}}, U\_t^{\mathrm{dem}}], n\_{\mathrm{eff}}^{\mathrm{var}}, n\_{\mathrm{eff}}(\bar{\rho})$ | Recording vector, live info, archive filter, demand interval, variance-/bias-adjusted effective counts | $\mathcal{I}\_t$ vs. $\mathbf{I}\_t^{\mathrm{rec}}$; $[L\_t^{\mathrm{dem}}, U\_t^{\mathrm{dem}}]$ vs. Ch. 44 $[L\_t, U\_t]$; $\mathcal{M}$ vs. $M\_{\mathrm{Leontief}}$; singular $\mathrm{DEFF}=0$ excluded |
| $\Delta R\_t, D\_t, Z\_t, \Delta, \phi, \varepsilon\_{\mathrm{ruin}}, e, h$ | Net reserve update, drawdown, raw shock, surge $> 0$, convex shortfall, ruin ceiling $\in (0, 1)$, unit shortfall/carrying debits | $e > 0$ ($e=1$ unit drawdown) vs. $\exp(1)$ and $e$-values; $h > 0$ vs. entropy |
| $t, r, r\_{\mathrm{ruin}}, t\_{\mathrm{ruin}}, \tau, T, T\_{\mathrm{episode}}, \mathrm{TTS}\_{\mathrm{survival}}, \mathrm{TTR}\_{\mathrm{eff}}, \mathrm{TTR}\_{\mathrm{recovery}}, \mathcal{D}\_{\mathrm{diag}}$ | Turn $t$, shift $r=t+1$, ruin shift/turn, later index $\tau > t$, horizon, tenure, runway, recovery latencies, ex-post pair | Discrete $\tau > t$ vs. continuous Brake 3 latencies in [Ch. 50](50-methodological-families-reflexivity.md) §9.3.3; $\mathcal{D}\_{\mathrm{diag}}$ strictly retrospective |

#### Reference A. Environment, absorbing ruin, and Harsanyi screening (§1.1 to §1.2)

- **State & fatigue updates:** Each shift executes $O\_t \sim \mathcal{M}(\mathbf{Y}\_t, \mathbf{I}\_t^{\mathrm{rec}})$ (bitemporal vintages) $\to$ gates/seal $\to$ $A\_t$ $\to$ $\mathbf{Y}\_{t+1} \sim \mathcal{T}(\mathbf{Y}\_t, A\_t, \boldsymbol{\omega}\_t)$, $R\_{t+1}^{\mathrm{bal}} = R\_t + \Delta R\_t(A\_t, S\_t)$, $R\_{t+1} = \max(0, R\_{t+1}^{\mathrm{bal}})$ while $\mathrm{ruined}\_t = 0$ ($0$ once ruined), $\mathrm{ruined}\_{t+1} = 1$ iff $\mathrm{ruined}\_t = 1$ or $R\_{t+1}^{\mathrm{bal}} \le 0$ ($R\_0 > 0, \mathrm{ruined}\_0 = 0$), and $W\_{\mathrm{allostatic}, t+1} = \max(0, W\_{\mathrm{allostatic}, t} + \Delta W\_{\mathrm{load}, t} - \Delta W\_{\mathrm{rest}, t})$ (**Sterling & Eyer 1988**; **McEwen 1998**). Under no-resupply unit-debit drawdown ($e = 1$), ruin strikes when $S\_t \ge C\_t + R\_t$ ($R\_t > 0$), locking $C\_\tau = 0$ ($\tau > t$); positive one-step risk holds iff $P(D\_t \ge R\_t \mid \mathcal{I}\_t, A\_t) > 0$ (catching equality $D\_t = \min(Z\_t, R\_t)$).
- **Harsanyi screen:** Because $\mathcal{L}\_{\mathrm{vital}} = +\infty$ on $R\_{t+1}^{\mathrm{bal}} \le 0$ causes unweighted expected-loss paralysis, recalling **Harsanyi (1975)**, require $P(R\_{t+1}^{\mathrm{bal}} \le 0 \mid \mathcal{I}\_t, A\_t) \le \varepsilon\_{\mathrm{ruin}} \in (0, 1)$ per step (routing unavailable warrants or empty feasible sets to `Regime III-B`/`III-A`), then minimize $\mathbb{E}[\phi((S\_t - C\_t)\_+) \mid R\_{t+1}^{\mathrm{bal}} > 0, \mathcal{I}\_t, A\_t]$ where finite ($e = 1$ at fixed $R\_t > 0$ bounds non-decreasing $\phi$ by $\phi(R\_t)$; heavy-tail divergence in [Chapter 46](46-non-identical-asymmetry-heavy-tails.md)).
- **Queue limits:** For stationary finite-second-moment $GI/G/1$ queues ($\lambda > 0$, $\sigma\_a^2, \sigma\_s^2, c\_a^2, c\_s^2 < \infty$, $c\_a^2 + c\_s^2 > 0$, $C\_t > 0$, $\rho\_t = \mathbb{E}[S\_t]/C\_t \in (0, 1)$), **Kingman (1962)** bounds single-queue mean wait above by $\lambda(\sigma\_a^2 + \sigma\_s^2)/[2(1 - \rho\_t)]$, whereas **Kingman (1961)** requires regular-family hypotheses as $\rho\_t \to 1^-$ (vanishing mean gap in fixed time units, positive finite limiting mean interarrival time and variance, uniformly integrable squared increments; [Appendix D](appendix-d-claim-ledger.md)) for asymptotic scaling with $W(\rho\_t) = \rho\_t/(1 - \rho\_t)$. Under Pareto tails, $\alpha > 2$ preserves finite variance, $1 < \alpha \le 2$ breaks variance, and $\alpha \le 1$ destroys finite mean (breaking $\lambda > 0$ on interarrivals or subcritical load on service/demand $S\_t$).

#### Reference B. Priority order and non-export seal (§1.3)

- **Chapter 41 §5 refusal parity:** **(1a)** Latched halt, tampering, or alarm corruption $\implies$ **Regime III-B**; **(1b)** missing, expired, uncalibrated, negative, or non-finite clock $\implies$ **Regime III-A**; **(1c)** fresh valid clocks separate time clearance from custody seals, applying Brake 3's non-renewable sunset, fast-path comparator $\mathrm{TTR}\_{\mathrm{eff}}^{\mathrm{fast}}(\mathcal{I}\_t)$, lower-boundary halt, and hysteresis deadband canonically per [Chapter 50](50-methodological-families-reflexivity.md) §9.3.3; **(2)** unsealed slot or open $T\_1$ reopening $\implies$ **III-A**, and breached vital/governance floors trigger inward non-exporting restoration; **(3a)** validate $[L\_t^{\mathrm{dem}}, U\_t^{\mathrm{dem}}]$ ($L\_t^{\mathrm{dem}} \ge 0$, non-inverted, finite; $0 \le L\_t^{\mathrm{dem}} = U\_t^{\mathrm{dem}}$ valid locally), $0 \le p\_{L,t} \le p\_{U,t} \le 1$, finite $C > 0$, $L\_{\mathrm{affected}} > 0$, $\eta\_{\mathrm{mit}} \in [0, 1]$ ($\eta\_{\mathrm{mit}} = 0 \implies [L\_t, U\_t] = [0, 0]$), and material validity; **(3b)** non-authorizing comparison of $[L\_t, U\_t]$ vs. $C$ (distinct from $[L\_t^{\mathrm{dem}}, U\_t^{\mathrm{dem}}]$ vs. $C\_t$), branch naming, and lethal-abstention/infeasible-probe refusals; **(4)** fresh exact-candidate external non-export seal (missing, stale, altered, or mismatched $\implies$ **III-A**; **III-B** only on Step 1 halt/tamper/alarm triggers).
- **Slack exemption:** Dropping idle buffer $B\_t$ requires **all four**: strict reversibility, hard budget (**Kornai 1986** bailouts excluded), independently unreachable ruin on the proposed bufferless trajectory, and attested planned carrying drain strictly exceeding avoided reversible shortfall, alongside active $S\_{\mathrm{epi}}, S\_{\mathrm{gov}}$ and exact pre-sealed non-export (realized spillover stays *ex post* in $\Theta\_{\mathrm{basin}}$).

#### Reference C. Carrying-drain algebra, tenure, and ex-post folds (§1.3 to §1.4)

- **Carrying drain & served-harm ratio:** Over completed shifts $r = 1, \dots, T$ (turns $t = r - 1$), calm baseline $\bar{S}$ ($T - 1$ shifts), surge $\bar{S} + \Delta$ ($\Delta > 0$) on shift $T$, $R\_0 > 0$, matching reserve-unit charges $e, h > 0$, and $B > 0$: lean ($C\_{\mathrm{lean}} = \bar{S}$) debits $e\Delta$ ($R\_T^{\mathrm{bal}} > 0 \iff R\_0 > e\Delta$); without a surge, carrying debit hits ruin at $r\_{\mathrm{ruin}} = \lceil R\_0/(hB) \rceil$ ($C\_\tau = 0$ for $\tau \ge r\_{\mathrm{ruin}}$, preempting the surge if $(T - 1)hB \ge R\_0$). Under idle-only charging: for $0 < B \le \Delta$, $(T - 1)hB + e(\Delta - B) > e\Delta \iff (T - 1)h > e$ ($T \ge 2$; all-$B$: $Th > e$), with $(T - 1)h < e$ reducing debit and equality tying; for $B \ge \Delta$, $ThB - h\Delta > e\Delta \iff ThB > (e + h)\Delta$ (all-$B$: $ThB > e\Delta$). For fixed harms $H\_A, H\_B > 0$ and integer served counts $k\_i = s\_i T \in \lbrace 1, \dots, T \rbrace$ ($k\_i = 0$ undefined), ratio $(H\_A/H\_B)(k\_B/k\_A) \le T(H\_A/H\_B)$ at fixed $T$ and diverges whenever $k\_B/k\_A = s\_B/s\_A \to \infty$ as $T \to \infty$.
- **Tenure & ex-post folds:** $T = \lceil \max(T\_{\mathrm{episode}}, \mathrm{TTR}\_{\mathrm{recovery}}) \rceil$ aligns integer shift horizons alongside within-window availability, consolidated unencumbered terminal reserve floors, obligation-bound clawback escrow, and pre-outcome locks protecting $F\_1$ to $F\_5$ over $\Theta\_{\mathrm{basin}}$ (motivated by **Ostrom 2010**). Post-close $\mathcal{D}\_{\mathrm{diag}}$ folds strictly *ex post*: three axes if surviving; two non-vital axes plus separate ruin record after post-survival ruin (incomparable to survivors); ruin plus $\Theta\_{\mathrm{basin}}$ only (omitting $M\_{\mathrm{Leontief}}$) on first-step ruin.

## Bridge

The sequential loop links heavy-tailed world demand and an absorbing zero barrier with a skewed, clustered ledger and an institution acting under proxy pressure and bounded attention. The naive optimizer breaks that loop before estimation even starts by treating the recorded average $\bar{O}\_t$ as an exact answer inside an unexamined question. [Inquiry, Framing, and Antidogmatic Openness](43-inquiry-openness-multiverse.md) opens that question first by enforcing Cromwell's probability floor, publishing standpoint gaps in cost-loss cutoffs, separating severe tests from underpowered safety claims, auditing premise rigging, mapping modeling sensitivity with specification curves, and controlling false discoveries across pre-registered specifications via $e\text{-BH}$ under valid null-calibrated $e$-values.
