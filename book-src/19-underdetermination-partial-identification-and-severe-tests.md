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

Picture a bank risk committee on a Monday morning. Its thin-tailed loss model has breached its monthly limit three times in four weeks, yet the bell curve stays pinned to the wall. Nobody retires it. Instead, the risk officer pins breach one on a late vendor feed, breach two on a holiday gap, and breach three on brief dealer withdrawal. By noon, every miss sits inside its own tidy excuse, and the core theory walks away unscathed without risking one fresh guess about Tuesday.

That scene is not unique to finance; it marks a built-in weakness of empirical work. No datum arrives bare. A mercury thermometer trusts thermal expansion, a hospital score trusts billing codes, and a survey definition decides who enters the denominator. Philosophers call this the **theory-ladenness of observation**, because raw data never act as a spotless oracle.

Other traditions caught that trap long before modern European philosophy named it. In the Pāli *Kālāma Sutta*, listeners refuse claims backed only by report, lineage, habit, or a teacher's fame, testing directly among the wise what brings harm versus help (Bodhi 2012). In eleventh-century Cairo, Ibn al-Haytham wrote *Al-Shukūk ʿalā Baṭlamyūs*, or *Doubts Concerning Ptolemy*, demanding logical proof paired with observable checks over deference to old masters (Sabra & Shehaby 1971). In *Kitāb al-Manāẓir*, *The Optics*, he honed controlled variation, *iʿtibār*, into a public repeat test any rival could run (Sabra 1989).

Now bring five philosophers of science into that Monday bank meeting.

Karl Popper goes straight for the bell curve on the wall (Popper 1959 [1934]). No mountain of calm quarters proves a universal law true, yet one real counterexample refutes a strictly universal claim by deduction. Statistical laws behave differently. A Gaussian curve assigns positive density to every finite value and positive probability to every nonempty open interval, so one bare draw cannot refute it. It demands pre-set rejection rules and severity bars *before* data arrive. Either way, content grows with what a claim dares to forbid. Call yesterday's rally "confidence" and tomorrow's crash "sentiment," and you forbid nothing. Without a non-empty **forbidden set** or pre-set rejection zone, Popper wants that wall chart gone.

Pierre Duhem grabs Popper's sleeve at once (Duhem 1906). That bell curve never walked in naked. It arrived lashed to vendor feeds, holiday rules, and dealer quotes, facing reality as one bundle, *tout un ensemble*. When reality pushes back, logic convicts only the bundle, never the single guilty clause, leaving disciplined judgment, *bon sens*, to hunt the fault. W. V. O. Quine widens that web across every belief in the building (Quine 1951). Thomas Kuhn raises the stakes further, showing how rival paradigms redraw what counts as a valid gauge or real question (Kuhn 1962). P. Kyle Stanford adds the quietest chill of all with the **problem of unconceived alternatives**: the best explanation for those three breaches may not even sit on Monday's agenda (Stanford 2006).

Just as outsiders mutter that the risk officer is lying, Ludwik Fleck taps the glass (Fleck 1935/1979). What looks from the street like cynical spin often works inside a closed team as a sincere **harmony of illusions**, *Harmonie der Täuschungen*. Inside a shared **thought style**, *Denkstil*, tools, feeds, and patches interlock until every excuse feels like common sense. Fleck splits **active connections**, the habits built by the group, from **passive connections**, the resistance felt as pushing back. Because Fleck kept both braided inside the thought style, Stochology bolts on an outside brake: absorbing barriers on $P\_1$ and Kimball's irreducible Type III floor (Kimball 1957). A room can harmonize its story flawlessly while unmodeled losses bleed capital down to ruin.

Who referees between Popper's impatience and endless excuses? Imre Lakatos steps up (Lakatos 1970, pp. 175–176 n. 2–3; 1971). Judge sequences of models, not single frames. Shield the **hard core** and tweak the **protective belt** only when shifts stay **theoretically progressive** (forecasting novel facts) and **empirically progressive** (passing fresh tests). Otherwise, the shop is **degenerating** into three crisp grades of rescue excuse:

- ***ad hoc*₁** adds zero new empirical content.
- ***ad hoc*₂** predicts novel excess content, none of which gets corroborated. That covers both failed checks and uncorroborated excess. The risk officer may put a new explanation on record before Tuesday. It earns no credit on Monday; first it has to survive a fresh test. An independent referee sets the deadline for that test and keeps it shorter than the shortest certified time before losses hit ruin, because sealing a guess without testing it buys zero proof (Formal Note §1).
- ***ad hoc*₃** scores corroborated facts cut loose from the programme's positive heuristic.

Stochology closes Lakatos's slow historical alibi by pairing it with *ex-ante* severity checks (Mayo 1996; 2018). Every auxiliary tweak spends from a pre-registered belt budget $K\_{\max}$ locked *before* Monday morning. Counting tweaks reins in *ad hoc*₁ and *ad hoc*₂ drift without pretending to automate qualitative calls on *ad hoc*₃ continuity.

Before anyone dismisses a fledgling model outright, Paul Feyerabend urges restraint (Feyerabend 1970). Young rival theories routinely stumble early while their math and gauges stay half-built. Shoot every laggard on sight and you crush **counter-induction**, the bold test of ideas clashing with consensus before new tools catch up. Endless patience breeds empty excuses; trigger-happy rejection kills discovery. You stay sane only by pairing pre-set budgets with tests built to catch error.

## 2. Severe Testing Against Selective Reporting

Walk from the bank into a medical journal office. A randomized trial boasts a crisp, significant win on its headline endpoint. Across town, its original protocol sits buried in an ethics archive. It names a different primary endpoint and lists a string of side effects that never reached print.

Is that selective silence rare? Hardly. Chan and colleagues audited 102 randomized trials across 122 articles and 3,736 outcomes approved in Copenhagen and Frederiksberg from 1994 to 1995 (Chan et al. 2004). Checking original protocols against final papers, they found 62% of trials altered, added, or dropped at least one primary outcome. On average, half of efficacy outcomes, 50%, and 65% of harm outcomes went partly unreported. Statistically significant outcomes were more likely to be fully reported. Significant efficacy outcomes held pooled odds ratio 2.4 for full reporting, with 95% CI 1.4–4.0, while harm outcomes hit 4.7, with 95% CI 1.8–12.0 (Chan et al. 2004).

Did statutory registries seal the leak? Not nearly enough. Under the 2016 Final Rule implementing FDAAA 2007, DeVito, Bacon, and Goldacre checked 4,209 applicable trials due on ClinicalTrials.gov (DeVito, Bacon, & Goldacre 2020). Only 1,722 submitted results on time within one year, just 40.9% with 95% CI 39.4–42.2. Only 2,686 submitted results at all, or 63.8% with 95% CI 62.4–65.3. Those counts included submitted results still in quality control, not only publicly posted entries.

Tracking 67 trials across *NEJM*, *The Lancet*, *JAMA*, *BMJ*, and *Annals of Internal Medicine*, the COMPare audit found just 9 with no discrepancies and 58, or 87%, with discrepancies (Goldacre et al. 2019). On average, 76% of pre-specified primary outcomes were correctly reported, ranging from 25% to 96%. Of 818 pre-specified secondary outcomes, 450 (55.0%) were correctly reported as secondary outcomes and 451 (55.1%) were reported anywhere, ranging from 31% to 72%, while 365 novel outcomes appeared without declaration, a mean of 5.4 per trial. Only 29, or 43%, posted a public protocol, and only 23 of 58, or 40%, had correction letters published, after a median delay of 99 days (Goldacre et al. 2019).

Quiet outcome swaps gut nominal error rates. John P. A. Ioannidis argued that chasing weak ideas with low odds, tiny samples, and loose analysis turns most published wins false (Ioannidis 2005). Steven N. Goodman and Sander Greenland fired back sharply, warning that Ioannidis draped harsh bias parameters across varied fields as one vat (Goodman & Greenland 2007). Judge studies one by one, not by blanket cynicism. Hold both halves together: low power plus flexible tweaks inflate false hits, yet rigorous appraisal beats lazy despair.

Large replication drives put hard numbers on that gap. The Open Science Collaboration reran 100 studies from three psychology journals (Open Science Collaboration 2015). Originally, 97% claimed significance: 93 below $p < .05$ and four borderline up to $p = 0.0567$. Replications hit just 36%, or 35 of 97 positive originals, as mean effect size across 99 pairs fell from $r = 0.403$ to $r = 0.197$ (Open Science Collaboration 2015).

Why did weak habits endure? Smaldino and McElreath scanned 44 reviews of behavioral research from 1960 to 2011 (Smaldino & McElreath 2016). Mean power for small effects, $d = 0.2$ at $\alpha = 0.05$, sat flat at 0.24 with no rise over fifty years and $R^2 = 0.00097$. In their evolutionary model rewarding paper count, selection dragged method quality down and drove false hits up even when half of all claims got replicated (Smaldino & McElreath 2016).

Deborah Mayo built **error-statistical severe testing** to halt both weak false safety and outcome fishing (Mayo 1996; 2018). Under the **Severity Principle**, data $\mathbf{x}\_0$ back hypothesis $H$ only when $\mathbf{x}\_0$ fits $H$ *and* the test stood a high chance of printing something *more discordant* with $H$ had $H$ been false (Mayo 2018). A tiny, noisy probe that lets real danger hide in a wide band is "bad evidence, no test." Its quiet pass shows dull gear, not safe ground.

Test dozens of cuts until one glows green, and severity vanishes. Andrew Gelman and Eric Loken called that trap the "garden of forking paths" (Gelman & Loken 2014). Even without fraud, data-driven forks turn noise into flashy claims. One check must run *before* any severity number counts: **statistical adequacy** (Spanos 2021). Verify that data obey the test's rules: independence, tail shape, and steady parameters. Treat clustered hospital weeks as independent draws, and nominal *p*-values boast rigor nobody earned. To bare hidden forks, **multiverse analysis** and **specification curve analysis** plot outcomes across every defensible pipeline (Steegen et al. 2016; Simonsohn, Simmons, & Nelson 2020).

Yet even spotless pre-registration and infinite rows hit a harder wall when missing rows or unseen counterfactuals stay blank. That wall hands the job to partial identification.

## 3. Partial Identification: The Width Is the Finding

Textbooks push analysts to stuff every gap with a tidy guess until the algebra spits out one crisp point. Charles Manski split **sampling uncertainty** from **identification uncertainty** for good (Manski 1989; 1990; 2003). Sampling noise shrinks as you gather more draws from one fixed rule. More draws through the same observation gate can quiet sampling noise, but cannot narrow the range left open by what the study never observed (Manski 1989; 1990; 2003). Missing values live in vanished rows or unseen counterfactuals no design ever logged.

Take a bounded outcome $Y \in [y\_{\min}, y\_{\max}]$. Run a randomized relief trial ($D = 1$ treated, $D = 0$ control) where some families drop out before follow-up ($R = 0$). Assume dropouts match survivors on average, and you just assumed **mean independence of outcomes and retention within each arm**, a premise observed outcomes alone cannot verify and one weaker than full missing completely at random. Manski asks a blunter question: what do the logged rows prove with zero guesses? Stuff the worst possible value $y\_{\min}$ into missing treated rows and the best value $y\_{\max}$ into missing controls for the sharp lower bound. Swap extremes for the sharp upper bound (Manski 1989; 1990; 2003).

Its width equals the outcome range $(y\_{\max} - y\_{\min})$ times the sum of both arms' dropout shares. Grow $n$ to a billion, and that width never budges. In an observational study with full reporting, every unit still hides its twin state: treated rows hide untreated fates, and controls hide treated ones. Cross-subtracting extremes freezes the no-assumption width at $y\_{\max} - y\_{\min}$, no matter how closely baseline columns match (Manski 1990; 2003).

**The width is the finding.** Manski named the trade-off the **Law of Decreasing Credibility**: tighter bounds always buy narrowness by spending credibility (Manski 2003). Francesca Molinari contrasted **non-refutable assumptions** like ignorability without exclusions, which force a point with zero risk of clash, against **refutable assumptions** like instruments or monotonicity, which expose themselves to empty sets (Molinari 2020). When people self-select for gain, shortcuts snap fast. Without error assumptions, even the *sign* of selection bias goes unidentified, while two-stage fixes lean on normality and Roy self-selection breaks mild ordering easily (Heckman 1977; Roy 1951).

LaLonde's NSW job-training test, told in full in [Chapter 18](18-the-world-and-the-archive-selection-and-silence.md), shows that fragility raw (LaLonde 1986). Swapping in CPS-1 flipped the earnings verdict. Matching edged near the trial figure only by spending non-refutable ignorability beside checkable common support (Dehejia & Wahba 1999).

Two sharp tools trim worst-case bands without inventing bell tails:

- **Differential attrition with monotone retention:** When treated units stay logged more often than controls ($p\_{\mathrm{obs},1} \ge p\_{\mathrm{obs},0} > 0$), assume treatment never pushes out someone who would stay under control, so $R(1) \ge R(0)$. Trim excess share $q = 1 - p\_{\mathrm{obs},0}/p\_{\mathrm{obs},1}$ off the top, then bottom, of treated scores (Lee 2009). No bounded range $[y\_{\min}, y\_{\max}]$ is needed. What is the price? The bound covers *only* always-observed units, never the full crowd, and breaks if monotonicity flips.
- **Competing risks and right-censoring:** Survival logs end when a rival cause strikes or tracking stops. Standard **Kaplan-Meier** curves assume dropouts share active risk, an untestable premise (Kaplan & Meier 1958). Arthur V. Peterson Jr. replaced that premise with sharp bounds bracketing cause-$j$ net survival between crude all-cause survival below and one minus cumulative cause-$j$ incidence above (Peterson 1976). Cohort censoring bounds work the same way.

Add finite-sample noise atop a wide bound, and Guido W. Imbens and Charles F. Manski stop a sneaky error (Imbens & Manski 2004). Imagine a marble resting on a wide plank: wobble can bump it off the left edge or right edge, rarely both at once. Two-sided padding covers the **whole identified set**. Aiming at **pointwise coverage of one true value** lets the cutoff slide from a two-sided quantile down to a one-sided quantile as width dwarfs noise. Jörg Stoye later added never-empty guarantees (Imbens & Manski 2004; Stoye 2009; 2021). Pair that with Mayo: a directional claim clears a real bar only when its adaptive lower edge clears it under checked adequacy, full frames, and physical limits (Mayo 2018).

Three traps still crack sloppy Manski bounds. First, **contractual caps versus physical ceilings**: using an insurer's payout limit hides the real tail. Second, **unbounded tails**: without a finite physical ceiling, worst-case widths stay infinite. Third, ***Not askable* exclusions**: people dropped before a roster opens leave zero blank rows behind. Ancient stone scholars nailed the cure. Under the Leiden Convention, editors bracket guesses, dot missing gaps, and plant warning daggers (*crux desperationis*) on hopeless breaks instead of carving fake smooth stone (van Groningen 1932). Partial identification brings the Leiden Convention to numbers.

## 4. Sequential Betting, Arbitrary Dependence, and Multiple Hypotheses

Now step into a live watch desk checking alerts every week across dozens of linked sites. Fixed-horizon *p*-values snap under two daily habits: **optional stopping** (peeking until luck crosses a bar) and **arbitrary dependence** (shared patients, gauges, markets, or baselines).

Anytime-valid inference shuts the peeking door by turning testing into a fair betting game against the null (Ville 1939; Shafer 2021; Howard et al. 2021; Ramdas et al. 2023; Grünwald, de Heide, & Koolen 2024). At step $i$, stake current wealth on a non-negative sequential ***e*-value**, $e\_i \ge 0$, whose expected value under every null consistent with history $\mathcal{F}\_{i-1}$ never tops one ($\mathbb{E}\_{H\_0}[e\_i \mid \mathcal{F}\_{i-1}] \le 1$). Multiply bets across time to form a test supermartingale starting at one. Jean Ville proved no fair game climbs on average: the odds that wealth *ever* reaches $1/\alpha\_{\mathrm{test}}$ at *any* data-driven stopping time stay at or below $\alpha\_{\mathrm{test}}$ (Ville 1939; Howard et al. 2021).

That same betting budget reins in Duhem-Quine belt tweaks without strangling discovery. Pre-register a finite cap $K\_{\max}$ of helper variants *before* data arrive, splitting unit wealth across $1 + K\_{\max}$ branches on one filtration. The average stays valid under the intersection null. Deflate every winner by $1/(1 + K\_{\max})$, and family-wise error stays capped across the whole menu (Ramdas et al. 2023).

Now try cheating with post-hoc patches weighted $(1 + j)^{-1}$. What happens? That harmonic sum zooms past one and diverges as patches pile up. The unnormalized harmonic schedule blows the unit wealth budget and forfeits uniform control. When reality truly breaks a hard core, honest custody logs every miss forever, reopens the event algebra counter-inductively, and starts a fresh out-of-sample *e*-process on newly sealed rows.

What if you monitor $K$ hypotheses at once across wards, markets, or genes? Yoav Benjamini and Yosef Hochberg framed the **false discovery rate** (FDR), capping the average share of false alarms among rejections (Benjamini & Hochberg 1995). Raw BH assumes independence or narrow positive links among *p*-values. Under weird, negative, or hostile correlation, raw BH loses grip unless heavily taxed.

Vladimir Vovk and Ruodu Wang cracked that wall with a clean gem. Averaging *p*-values breaks under arbitrary correlation, yet **any average of valid *e*-values stays valid under any dependence** by linearity of expectation (Vovk & Wang 2021). Ruodu Wang and Aaditya Ramdas then built ***e*-BH** (Wang & Ramdas 2022). Sort $K$ sequential *e*-values high to low as $e\_{(1)} \ge \dots \ge e\_{(K)}$, and reject the top $k^\ast$ hypotheses, where $k^\ast$ is the largest index with $k^\ast e\_{(k^\ast)} / K \ge 1/\alpha\_{\mathrm{FDR}}$. Under **arbitrary dependence**, shared rows, and peeking, FDR stays at or below $\alpha\_{\mathrm{FDR}}$ (Wang & Ramdas 2022). Slight conservatism against ideal fixed-horizon cuts buys validity across arbitrary dependence and at any stopping time where the *e*-values stay valid relative to the available filtration (Grünwald, de Heide, & Koolen 2024).

## 5. Confounding Sensitivity, Doubt Manufacture, and Vital Precaution

Build a bright fire wall between two look-alike letters. Lowercase sequential ***e*-values** are forward betting multipliers against a null (Vovk & Wang 2021; Wang & Ramdas 2022). Uppercase **confounding *E*-values** are a totally separate backward sensitivity check (Ding & VanderWeele 2016; VanderWeele & Ding 2017). They ask: how strongly must a hidden confounder link to *both* exposure and outcome to erase an observed risk ratio? Blending the two mixes two completely different scales (VanderWeele & Ding 2017).

Where did confounding *E*-values come from? Mid-century epidemiology (VanderWeele & Ding 2017). Studying lung carcinoma, Richard Doll and Austin Bradford Hill checked selection, interviewer bias, record slips, and reverse causation (Doll & Hill 1950). They named smoking a major cause while admitting passive records cannot kill every hidden common cause. Critics promptly invoked phantom genes. The Surgeon General's Advisory Committee answered with Jerome Cornfield's floor argument (Advisory Committee to the Surgeon General of the Public Health Service 1964). A hidden factor erases a big link only if its ties to smoking and cancer *both* clear a brutal minimum. No plausible rival cleared the heavy-smoking slope.

A sharp bounding factor freed Cornfield's logic from parametric assumptions (Ding & VanderWeele 2016). A follow-up note packaged that symmetric floor as the confounding *E*-value (VanderWeele & Ding 2017). Look how neatly it punctures a staple political ploy mapped by Naomi Oreskes and Erik M. Conway: **agnotology**, manufacturing doubt over tobacco, acid rain, ozone, chemicals, and climate by demanding zero conceivable confounding before acting (Oreskes & Conway 2010). Naming the exact dual-link strength turns fog into a sharp, testable claim.

Still, by Manski's Law of Decreasing Credibility, a huge confounding *E*-value checks **only unmeasured confounding** on the risk-ratio scale (Manski 2003; VanderWeele & Ding 2017). It offers zero shield against bad measurement, buried harm endpoints, forged archives, or *Not askable* groups left off the sheet (Chan et al. 2004). Printing one on a point estimate while hiding a confidence bound near one inflates safety just as badly (VanderWeele & Ding 2017).

Proof bars and vital precautions also price errors differently. Under **inductive risk**, the cost of getting it wrong informs how much proof suffices before declaring safety, without twisting the data itself (Rudner 1953; Douglas 2000). Before March 1996, Britain's mad-cow inquiry showed the price of inverting that rule: cheap, reversible safeguards waited for near-certain causal proof while public exposure marched right on (Phillips et al. 2000). Living normativity (Canguilhem 1943/1966) and Wassily Leontief's hard floor (Leontief 1941) point to one rule: **the minimum is not a weighted sum.** Crisp precision in one column never pays for vanished voices or irreversible harm outside the fence.

## 6. Strategic Reading Rules Across Fog and Archive

Each tool in this chapter plugs one crack between World and Archive. None swaps for another.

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

Capping false discoveries with *e*-BH never cures biased selection. Wide Manski bounds never resurrect buried trial endpoints (Chan et al. 2004; Goldacre et al. 2019). And a towering confounding *E*-value still leaves causal intervention and blame wide open (VanderWeele & Ding 2017).

## Formal Note

*Symbolic derivations of severe testing, sharp bounds, and confounding $E$-values aligned with [Appendix A](appendix-a-mathematics.md) and [Appendix E](appendix-e-lexicon.md). Sequential *e*-values ($e\_i, e\_k$) and cumulative wealth ($E\_t^{(j)}$) stay strictly distinct from the retrospective confounding $E$-value ($E\_{\mathrm{conf}}$, VanderWeele & Ding 2017).*

### 1. Duhem-Quine Negation and Pre-Registered Variant Dilution

Suppose core hypothesis $H$ together with auxiliary premises $A\_1, \dots, A\_k$ deductively entails observation $O$:

$$H \land A\_1 \land \cdots \land A\_k \implies O.$$

Observing $\neg O$ yields exclusively the disjunctive refutation $\neg H \lor \neg A\_1 \lor \cdots \lor \neg A\_k$, isolating failure to the conjunction rather than to $H$ alone (Duhem 1906; Quine 1951). For $1 + K\_{\max}$ sequential variants pre-declared at $t = 0$ on a common filtration $(\mathcal{F}\_t)$ with $\mathbb{E}\_{H\_{0,j}}[E\_\tau^{(j)}] \le 1$ at every stopping time $\tau$:

$$E\_t^{\mathrm{adj}} = \frac{1}{1 + K\_{\max}} \sum\_{j=0}^{K\_{\max}} E\_t^{(j)}, \qquad R\_{\mathrm{Lakatos}}\bigl(E\_t^{(j)}, K\_{\max}\bigr) = \frac{E\_t^{(j)}}{1 + K\_{\max}}.$$

Under the intersection null $H\_0 = \bigcap\_{j=0}^{K\_{\max}} H\_{0,j}$ with common global valid law $P$, linearity gives $\mathbb{E}\_P[E\_\tau^{\mathrm{adj}}] \le 1$, so Ville's (1939) inequality guarantees $\mathbb{P}\_P(\sup\_{t \ge 1} E\_t^{\mathrm{adj}} \ge 1/\alpha\_{\mathrm{test}}) \le \alpha\_{\mathrm{test}}$. Under any single realized law $P$, letting $\mathcal{H}\_0(P) := \lbrace j \in \lbrace 0, \dots, K\_{\max} \rbrace : P \in H\_{0,j} \rbrace$ denote the true-null branches under $P$ (specializing to the full set when $P \in H\_0$), uniform branch deflation satisfies:

$$\mathbb{P}\_P\\!\left(\exists j \in \mathcal{H}\_0(P) : \sup\_{t \ge 1} R\_{\mathrm{Lakatos}}\bigl(E\_t^{(j)}, K\_{\max}\bigr) \ge \frac{1}{\alpha\_{\mathrm{test}}}\right) \le \sum\_{j \in \mathcal{H}\_0(P)} \mathbb{P}\_P\\!\left(\sup\_{t \ge 1} E\_t^{(j)} \ge \frac{1 + K\_{\max}}{\alpha\_{\mathrm{test}}}\right) \le \frac{|\mathcal{H}\_0(P)|}{1 + K\_{\max}}\,\alpha\_{\mathrm{test}} \le \alpha\_{\mathrm{test}}.$$

Unbudgeted post-hoc weights $(1 + j)^{-1}$ produce the harmonic sum $H\_{K\_{\mathrm{tweak}}+1} = \sum\_{j=0}^{K\_{\mathrm{tweak}}}(1 + j)^{-1} \ge 3/2 > 1$ for every $K\_{\mathrm{tweak}} \ge 1$, and dyadic grouping bounds partial sums from below by $\sum\_{j=0}^{2^m - 1}(1 + j)^{-1} \ge 1 + m/2 \to +\infty$; the unnormalized harmonic weight schedule exceeds the unit weight budget and no longer guarantees the unit initial-wealth condition uniformly over admissible branches (whereas fixed *ex-ante* nonnegative weights summing to at most one, such as $w\_j = 2^{-(j+1)}$, preserve Ville's guarantee while shrinking branch error budgets exponentially and raising each branch's crossing threshold to $E\_t^{(j)} \ge 2^{j+1}/\alpha\_{\mathrm{test}}$). Uniform deflation enforces multiplicity control only; it never proves Lakatosian novel corroboration, automates *ad hoc*₃ positive-heuristic continuity, or blocks opportunistic contraction of $\mathcal{F}\_t$ (Lakatos 1970; 1971). Specifically, distinguishing *ad hoc*₂ uncorroborated excess from untested pre-registered proposals requires sealing the proposal under look-through-independent external custody and completing corroborated tests within an independently adjudicated test horizon bounded above by a finite, independently certified lower survival bound ($\mathrm{TTS}\_{\mathrm{lower}}$); sealing alone remains strictly provisional.

*Constrained Fleckian harmony and absorbing-barrier floor:* In Kennedy and O'Hagan's (2001) discrepancy model $y(x) = \eta\_{\mathrm{sim}}(x, \theta) + \delta\_{\mathrm{disc}}(x) + \epsilon$, whenever the admissible class of discrepancies $\delta\_{\mathrm{disc}}$ is unrestricted, or closed under subtracting $\eta\_{\mathrm{sim}}(\cdot, \theta\_2) - \eta\_{\mathrm{sim}}(\cdot, \theta\_1)$ from an admissible $\delta\_{\mathrm{disc}, 1}$ on the calibration support, every shift $\theta\_1 \mapsto \theta\_2$ admits a compensating discrepancy $\delta\_{\mathrm{disc}, 2}(x) := \delta\_{\mathrm{disc}, 1}(x) - [\eta\_{\mathrm{sim}}(x, \theta\_2) - \eta\_{\mathrm{sim}}(x, \theta\_1)]$ preserving exact conditional observational equality everywhere on the calibration support; not marginal equality after integrating over a discrepancy prior, modeling Fleck's (1935/1979) self-reinforcing *Harmonie der Täuschungen*. Physical restrictions restore identifiability only insofar as they rule out that compensating fit on the calibration support. Yet if unmodeled passive resistance imposes deterministic loss $\ell\_t \ge g^2 > 0$ at every step without rescue, any finite vital reserve $R\_{\mathrm{res}, 0} > 0$ crosses the absorbing barrier ($\le 0$) within at most $T := \lfloor R\_{\mathrm{res}, 0} / g^2 \rfloor + 1$ steps ($R\_{\mathrm{res}, 0} - \sum\_{t=0}^{T-1}\ell\_t \le R\_{\mathrm{res}, 0} - T g^2 < 0$), regardless of intracollective consensus.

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

Consider $K \ge 1$ hypotheses with true-null set $\mathcal{H}\_0 \subseteq \lbrace 1, \dots, K \rbrace$ ($K\_0 := \lvert \mathcal{H}\_0 \rvert \le K$) and non-negative sequential *e*-values $e\_1, \dots, e\_K \ge 0$. Assume first the per-null validity bound $\mathbb{E}\_{H\_{0,k}}[e\_k] \le 1$ for every $k \in \mathcal{H}\_0$, which implies $\sum\_{k \in \mathcal{H}\_0} \mathbb{E}[e\_k] \le K\_0$ (Vovk & Wang 2021; Wang & Ramdas 2022). Order $e\_{(1)} \ge \dots \ge e\_{(K)} \ge 0$, fix $\alpha\_{\mathrm{FDR}} \in (0, 1)$, and set:

$$k^\ast := \max\left\lbrace k \in \lbrace 1, \dots, K \rbrace : \frac{k\\,e\_{(k)}}{K} \ge \frac{1}{\alpha\_{\mathrm{FDR}}} \right\rbrace$$

(with $k^\ast = 0$ if empty). Reject the set $\mathcal{S}$ of the top $k^\ast$ hypotheses ($\lvert \mathcal{S} \rvert = k^\ast$).

*Proof of arbitrary-dependence FDR control (Wang & Ramdas 2022):* For every realization and every $k \in \mathcal{H}\_0$:

- If $k \notin \mathcal{S}$, then $\frac{\mathbf{1}\lbrace k \in \mathcal{S} \rbrace}{\max(\lvert \mathcal{S} \rvert, 1)} = 0 \le \frac{\alpha\_{\mathrm{FDR}}}{K}\\,e\_k$ since $e\_k \ge 0$.
- If $k \in \mathcal{S}$, then $k^\ast = \lvert \mathcal{S} \rvert \ge 1$ and $e\_k \ge e\_{(k^\ast)} \ge \frac{K}{\alpha\_{\mathrm{FDR}}\\,k^\ast}$, rearranging directly to $\frac{1}{k^\ast} \le \frac{\alpha\_{\mathrm{FDR}}}{K}\\,e\_k$.

Summing over $k \in \mathcal{H}\_0$ and taking expectations without *any* independence or correlation assumption yields:

$$\mathrm{FDR} = \mathbb{E}\\!\left[\frac{\lvert \mathcal{S} \cap \mathcal{H}\_0 \rvert}{\max(\lvert \mathcal{S} \rvert, 1)}\right] \le \frac{\alpha\_{\mathrm{FDR}}}{K}\sum\_{k \in \mathcal{H}\_0}\mathbb{E}[e\_k] \le \frac{K\_0}{K}\\,\alpha\_{\mathrm{FDR}} \le \alpha\_{\mathrm{FDR}}.$$

Under the strictly weaker global condition $\sum\_{k \in \mathcal{H}\_0} \mathbb{E}[e\_k] \le K$ alone, the intermediate step $\frac{K\_0}{K}\\,\alpha\_{\mathrm{FDR}}$ does not apply; substituting $\sum\_{k \in \mathcal{H}\_0} \mathbb{E}[e\_k] \le K$ directly into $\frac{\alpha\_{\mathrm{FDR}}}{K}\sum\_{k \in \mathcal{H}\_0}\mathbb{E}[e\_k]$ yields $\mathrm{FDR} \le \alpha\_{\mathrm{FDR}}$.

Finally, note the Bayes-odds benchmark of Ioannidis (2005). For pre-study odds $R\_{\mathrm{odds}} > 0$, Type I error $\alpha\_{\mathrm{err}} \in (0, 1)$, and Type II error $\beta\_{\mathrm{err}} \in (0, 1)$:

$$\mathrm{PPV}\_{\mathrm{unbiased}} = \frac{(1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}}}{(1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}} + \alpha\_{\mathrm{err}}}.$$

Subtracting $1/2$ gives $\mathrm{PPV}\_{\mathrm{unbiased}} - \frac{1}{2} = \frac{(1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}} - \alpha\_{\mathrm{err}}}{2\bigl((1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}} + \alpha\_{\mathrm{err}}\bigr)}$, so more than half of unbiased nominal discoveries are true iff $(1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}} > \alpha\_{\mathrm{err}}$. With bias share $u \in [0, 1)$ converting otherwise negative probed findings into apparent positives (recovering $\mathrm{PPV}\_{\mathrm{unbiased}}$ at $u = 0$):

$$\mathrm{PPV}\_{\mathrm{biased}} = \frac{(1 - \beta\_{\mathrm{err}})R\_{\mathrm{odds}} + u\beta\_{\mathrm{err}}R\_{\mathrm{odds}}}{R\_{\mathrm{odds}} + \alpha\_{\mathrm{err}} - \beta\_{\mathrm{err}}R\_{\mathrm{odds}} + u - u\alpha\_{\mathrm{err}} + u\beta\_{\mathrm{err}}R\_{\mathrm{odds}}}.$$

*Declared limits:* This single-threshold odds expression treats diverse disciplines as one homogeneous pool and presupposes the bias share $u$ (Goodman & Greenland 2007); it warns against low-power, high-flexibility pipelines rather than replacing study-level audit.

## Bridge

Partial identification bounds, severe error-statistical tests, *e*-BH control under arbitrary dependence, and confounding *E*-value (VanderWeele & Ding 2017) sensitivity audits establish exactly how much uncertainty survives inside an observational archive before we call a pattern real. Yet confirming a pattern is non-spurious never reveals whether changing an institutional rule *causes* the world to move, or whether passive correlation is masquerading as a lever. [Causation, Intervention, and Counterfactuals](20-causation-intervention-and-counterfactuals.md) climbs from observational archives onto Pearl's three-rung ladder, anchoring causal surgery in John Snow's 1854 London cholera natural experiment (Snow 1855) and tracing how unequal base rates, proxy scorecards, and hidden missingness graphs bend every claim of "what works" and "who is responsible."
