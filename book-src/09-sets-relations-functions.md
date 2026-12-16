# Sets, Relations, Functions

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology CH09 · RELATIONS — Sets, Relations, Functions">
  <defs>
    <!-- Canonical Ring Gradient -->
    <linearGradient id="ch09-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <!-- 1. Atmospheric Cosmic Field -->
    <radialGradient id="ch09-glow" cx="52%" cy="52%" r="50%">
      <stop offset="0%" stop-color="#fbbf24" stop-opacity="0.24"/>
      <stop offset="48%" stop-color="#38bdf8" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#e11d48" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <!-- 3D Spherical Node Gradients -->
    <radialGradient id="ch09-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="ch09-ring-epi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <radialGradient id="ch09-core-epi" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="45%" stop-color="#3b82f6"/>
      <stop offset="100%" stop-color="#1d4ed8"/>
    </radialGradient>
    <linearGradient id="ch09-ring-vital" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6ee7b7"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
    <radialGradient id="ch09-core-vital" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#a7f3d0"/>
      <stop offset="45%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <linearGradient id="ch09-ring-gov" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <radialGradient id="ch09-core-gov" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="45%" stop-color="#f43f5e"/>
      <stop offset="100%" stop-color="#be123c"/>
    </radialGradient>
    <!-- Stókhos Reticle Gradients -->
    <radialGradient id="ch09-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#451a03"/>
    </radialGradient>
    <linearGradient id="ch09-gold-mira" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fef08a"/>
      <stop offset="45%" stop-color="#fbbf24"/>
      <stop offset="100%" stop-color="#d97706"/>
    </linearGradient>
    <radialGradient id="ch09-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#fde047"/>
      <stop offset="100%" stop-color="#d97706"/>
    </radialGradient>
    <!-- Ink curve gradient -->
    <linearGradient id="ch09-ink-curve" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="var(--logo-ink, #0f172a)"/>
      <stop offset="50%" stop-color="var(--logo-sub, #1d4ed8)"/>
      <stop offset="100%" stop-color="var(--logo-ink, #0f172a)"/>
    </linearGradient>
    <radialGradient id="ch09-set-epi" cx="45%" cy="45%" r="55%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.30"/>
      <stop offset="70%" stop-color="#2563eb" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#1e3a8a" stop-opacity="0.08"/>
    </radialGradient>
    <radialGradient id="ch09-set-vital" cx="55%" cy="45%" r="55%">
      <stop offset="0%" stop-color="#34d399" stop-opacity="0.30"/>
      <stop offset="70%" stop-color="#10b981" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#065f46" stop-opacity="0.08"/>
    </radialGradient>
    <linearGradient id="ch09-lens-fill" x1="64" y1="44" x2="64" y2="88" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#fde047" stop-opacity="0.32"/>
      <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0.28"/>
    </linearGradient>
    <linearGradient id="ch09-morphism-arrow" x1="38" y1="46" x2="90" y2="46" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#fef08a"/>
      <stop offset="45%" stop-color="#fbbf24"/>
      <stop offset="100%" stop-color="#d97706"/>
    </linearGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#ch09-glow)"/>
    <circle cx="46" cy="66" r="28" fill="url(#ch09-set-epi)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.6"/>
    <circle cx="82" cy="66" r="28" fill="url(#ch09-set-vital)" stroke="var(--logo-green, #10b981)" stroke-width="2.6"/>
    <path d="M 64 44.55 A 28 28 0 0 1 64 87.45 A 28 28 0 0 1 64 44.55 Z" fill="url(#ch09-lens-fill)"/>
    <path d="M 38 46 Q 63.29 20.71 88.59 44.62" stroke="url(#ch09-morphism-arrow)" stroke-width="3.2" stroke-linecap="round"/>
    <path d="M 82.83 43.81 L 90 46 L 87.81 38.83" stroke="url(#ch09-morphism-arrow)" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="36" cy="66" r="8.5" fill="url(#ch09-node-well)" stroke="url(#ch09-ring-epi)" stroke-width="3.0"/>
    <circle cx="36" cy="66" r="3.8" fill="url(#ch09-core-epi)"/>
    <circle cx="92" cy="66" r="8.5" fill="url(#ch09-node-well)" stroke="url(#ch09-ring-vital)" stroke-width="3.0"/>
    <circle cx="92" cy="66" r="3.8" fill="url(#ch09-core-vital)"/>
    <g>
      <circle cx="64" cy="66" r="7.4" fill="var(--logo-node-bg, #e2e8f0)"/>
      <circle cx="64" cy="66" r="6.4" fill="url(#ch09-pupil)" stroke="url(#ch09-gold-mira)" stroke-width="2.4"/>
      <line x1="54.40" y1="66.00" x2="59.80" y2="66.00" stroke="url(#ch09-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="68.20" y1="66.00" x2="73.60" y2="66.00" stroke="url(#ch09-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="64.00" y1="56.40" x2="64.00" y2="61.80" stroke="url(#ch09-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <line x1="64.00" y1="70.20" x2="64.00" y2="75.60" stroke="url(#ch09-gold-mira)" stroke-width="2.4" stroke-linecap="round"/>
      <circle cx="64" cy="66" r="2.2" fill="url(#ch09-gold-core)"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">PART II · THE BASES · MATHEMATICS</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">CH09 · RELATIONS</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="22.0" font-weight="800" letter-spacing="0.70">SETS, RELATIONS, FUNCTIONS</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#ch09-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="400" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.2"/>
    <circle cx="400" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <circle cx="415" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="430" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0"/>
    <circle cx="430" cy="78" r="1.6" fill="var(--logo-blue, #2563eb)"/>
    <circle cx="445" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-green, #10b981)" stroke-width="2.0"/>
    <circle cx="445" cy="78" r="1.6" fill="var(--logo-green, #10b981)"/>
    <circle cx="460" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="475" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="490" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">PARTITIONS AND EQUIVALENCE · PREORDERS · STRUCTURE-PRESERVING MAPS</text>
  </g>
</svg>
</figure>

> Grammar of spaces, equivalence, order, and recording maps, plus the counting root of the multilayer architecture.

## By the end of this chapter you can

1. **Recognize in practice (World):** Express outcome universes $\Omega$, event inventories $\mathcal{F}$, equivalence partitions, partial orders, and mereological part-whole links in set-theoretic notation, and spot where an intake schema omits real hazards.
2. **Audit the record (Archive):** Distinguish injective, surjective, and bijective recording maps, trace multi-element fibers $m^{-1}(y)$ that create partial identification, and verify why `part_of` relations must never be confused with taxonomic `is_a` kinds.
3. **Declare the boundary (Institution):** Explain how frozen $\sigma$-algebras $\mathcal{F}$ conceal unlogged events until expanded ($\mathcal{F} \subsetneq \mathcal{F}'$), why ordinal scores forbid arithmetic averages, and when full finite-set enumeration makes heavy formalisation unnecessary.

## 1. Sets and Measurable Spaces

A municipal dispatch center runs intake software that forces every call into one of six preset hazard boxes before a unit leaves the bay. When a chemical freight train derails, none of the boxes fit. Operators either leave the field blank or drop the call into generic traffic. Months later, a budget audit reads zero chemical emergencies and cuts hazmat funding.

Nothing in that mistake required an average or a probability. The institution simply mistook the categories on its screen for the hazards in the world. Part II begins with set theory because sets separate three linked planes before anyone computes a number: the **World** of possible events $\Omega$, the **Archive** that records a structured subset, and the **Institution** whose rules decide who can challenge and expand a blind record.

A **set** is a collection defined solely by what belongs to it. Write $x \in A$ when object $x$ is inside set $A$, and $x \notin A$ when it is not. Two sets are equal precisely when they hold the exact same members, no matter how they are named or ordered.

To see the basic operations at work, picture a tiny four-item set of dispatch call types:

$$U = \lbrace \text{traffic}, \text{fire}, \text{medical}, \text{chemical} \rbrace.$$

Suppose $A = \lbrace \text{traffic}, \text{fire} \rbrace$ lists the call types logged by day shift and $B = \lbrace \text{fire}, \text{medical} \rbrace$ lists call types needing ladder trucks. Five core operations build or carve up sets from these ingredients:

- **Union** $A \cup B = \lbrace x : x \in A \text{ or } x \in B \rbrace$ gathers everything in either set, giving $\lbrace \text{traffic}, \text{fire}, \text{medical} \rbrace$.
- **Intersection** $A \cap B = \lbrace x : x \in A \text{ and } x \in B \rbrace$ keeps only shared members, giving $\lbrace \text{fire} \rbrace$.
- **Set difference** $A \setminus B = \lbrace x : x \in A \text{ and } x \notin B \rbrace$ removes $B$ from $A$, leaving $\lbrace \text{traffic} \rbrace$.
- **Complement** $A^c = U \setminus A$ captures everything in $U$ left out by $A$, giving $\lbrace \text{medical}, \text{chemical} \rbrace$.
- **Cartesian product** $A \times B = \lbrace (a, b) : a \in A, b \in B \rbrace$ forms ordered pairs. Pairing each call type in $A$ with each call type in $B$ gives $2 \times 2 = 4$ ordered pairs: $(\text{traffic}, \text{fire})$, $(\text{traffic}, \text{medical})$, $(\text{fire}, \text{fire})$, and $(\text{fire}, \text{medical})$.

Now separate individual events from their labels. Let $\Omega$ be the universe of individual dispatch incidents $\omega \in \Omega$, and picture a two-column log whose fields are shift $X\_1 = \lbrace \text{day}, \text{night} \rbrace$ and call type $X\_2 = U$. Together, those columns form a feature grid $\mathcal{X} = X\_1 \times X\_2$ with $2 \times 4 = 8$ possible cells. More generally, a $k$-column table draws rows from $\mathcal{X} = X\_1 \times X\_2 \times \cdots \times X\_k$.

A **recording map** $\phi : \Omega \to \mathcal{X}$ sends each individual incident $\omega \in \Omega$ to its feature tuple $\phi(\omega) \in \mathcal{X}$. When $n$ observed incidents $S\_n = \lbrace \omega\_1, \dots, \omega\_n \rbrace \subseteq \Omega$ enter the log, they create an $n$-row record $\bigl(\phi(\omega\_i)\bigr)\_{i=1}^n$. If two separate day-shift collisions $\omega\_1 \ne \omega\_2$ occur, the table holds two rows, yet both land in the exact same cell $(\text{day}, \text{traffic})$.

Because distinct incidents can share one tuple whenever $\phi$ is non-injective, the set of populated cells $\mathcal{O}\_n = \phi(S\_n) \subseteq \mathcal{X}$ deduplicates repeated rows (kept distinct from the general archive codomain $\mathcal{A}$ in Section 3). Writing both sets down separates **unrecorded incidents** in the world ($\omega \in \Omega \setminus S\_n$) from **unpopulated feature cells** on the grid ($\mathcal{X} \setminus \mathcal{O}\_n$).

Empty cells in $\mathcal{X} \setminus \mathcal{O}\_n$ come from two distinct sources, and neither proves a world event is impossible. First, a cell can lie inside the map's reachable image $\phi(\Omega)$ yet stay empty because a finite sample $S\_n$ missed rare incidents. Second, a cell can lie outside $\phi(\Omega)$ altogether because the intake form excluded or redirected that category, just like the derailment forced out of the chemical slot.

For reachable empty cells missed by finite sampling, capture–recapture methods bound unseen classes using overlapping lists under explicit overlap and list-independence assumptions, which fail under negative list dependence or unequal catchability across lists (Chao 1987, 1989; Chao & Colwell 2017).

Before assigning any probability, an analyst must state which subsets of $\Omega$ count as answerable yes-or-no questions. Start with a tiny three-outcome trial $\Omega = \lbrace 1, 2, 3 \rbrace$, where each trial produces one outcome in $\Omega$. Listing every possible subset produces its **power set** $2^\Omega$, which has $2^3 = 8$ members: $\emptyset$, $\lbrace 1 \rbrace$, $\lbrace 2 \rbrace$, $\lbrace 3 \rbrace$, $\lbrace 1, 2 \rbrace$, $\lbrace 1, 3 \rbrace$, $\lbrace 2, 3 \rbrace$, and $\Omega$.

Now suppose a coarse sensor only flags whether outcome $1$ occurred. Its entire inventory of answerable questions shrinks to four sets:

$$\mathcal{F} = \lbrace \emptyset,\mkern4mu \lbrace 1 \rbrace,\mkern4mu \lbrace 2, 3 \rbrace,\mkern4mu \Omega \rbrace.$$

In plain words, the empty event $\emptyset$ is always false (the impossible event), and the whole universe $\Omega$ is always true (the certain event, since every trial lands in $\Omega$). If a no-incident outcome can happen, it must be modeled as its own member of $\Omega$, never as $\emptyset$. Between those extremes, $\lbrace 1 \rbrace$ asks whether $1$ occurred and $\lbrace 2, 3 \rbrace$ asks whether $1$ did not occur: if outcome $2$ occurs, the sensor stays quiet and the event $\lbrace 2, 3 \rbrace$ holds, not $\emptyset$.

Because $\lbrace 2 \rbrace$ is absent from $\mathcal{F}$, no calculation inside $\mathcal{F}$ can separate $2$ from $3$. Likewise, $\lbrace \emptyset, \lbrace 1 \rbrace, \Omega \rbrace$ fails complement closure because it includes $\lbrace 1 \rbrace$ without its complement $\lbrace 2, 3 \rbrace$.

On finite sets like $\lbrace 1, 2, 3 \rbrace$, listing every subset in $2^\Omega$ creates no paradox. Nor does uncountability alone forbid defining a measure on every subset (counting measure and point masses extend to the full power set). Trouble begins in Euclidean spaces like $\mathbb{R}$ and $\mathbb{R}^3$ once the axiom of choice (a set-theory rule permitting infinitely many arbitrary picks at once, deferred to [Chapter 15](15-probability-as-a-measure.md)) is admitted alongside the specific additivity, motion-invariance, and ordinary-length or ordinary-volume requirements below.

Two classic counterexamples mark that boundary in distinct dimensions. On the real line $\mathbb{R}$ (constructed in [Chapter 10](10-numbers-order-bounds.md)), **Vitali sets** rule out any countably additive, translation-invariant measure defined on the entire power set $2^{\mathbb{R}}$ that agrees with ordinary interval length on $[0, 1)$ (ruling out trivialities like assigning length zero to every set). In three-dimensional space $\mathbb{R}^3$, the **Banach–Tarski paradox** cuts a solid ball of positive finite volume $V > 0$ into finitely many non-measurable pieces and reassembles them by rigid rotations and translations into two solid balls of the same radius, ruling out any finitely additive measure on $2^{\mathbb{R}^3}$ that agrees with ordinary ball volume and stays invariant under those rigid motions.

Modern probability avoids those paradoxes by choosing a **$\sigma$-algebra** $\mathcal{F} \subseteq 2^\Omega$ on which the intended measure exists (such as the Borel sets on $\mathbb{R}$ or $\mathbb{R}^3$ for ordinary Euclidean length or volume). The closure rules alone do not exclude the paradoxes, because the full power set $2^\Omega$ satisfies all three rules below yet still cannot carry those Euclidean measures; selecting a compatible sub-$\sigma$-algebra is what avoids them. To form a valid question inventory, $\mathcal{F}$ must obey three closure rules:

- **Whole universe included:** $\Omega \in \mathcal{F}$ (which also puts the impossible empty event $\emptyset = \Omega^c$ inside $\mathcal{F}$).
- **Closed under complements:** whenever you can ask whether $A$ occurred ($A \in \mathcal{F}$), you can ask whether it did not ($A^c \in \mathcal{F}$).
- **Closed under countable unions:** whenever $A\_1, A\_2, \dots$ belong to $\mathcal{F}$, their union $\bigcup\_{i=1}^\infty A\_i$ also belongs to $\mathcal{F}$ (whose infinite-limit behavior belongs to [Chapter 11](11-sequences-limits-continuity.md)).

Think of $\mathcal{F}$ as a pre-registered question inventory. Sealing an archive freezes $\mathcal{F}$: any omitted hazard $E \notin \mathcal{F}$ remains invisible inside summary tables until the inventory expands to a finer algebra $\mathcal{F}'$ with $\mathcal{F} \subsetneq \mathcal{F}'$. Expanding $\mathcal{F}$ governs future recordings and can reclassify past rows only when uncollapsed discriminating evidence was retained; once past detail is discarded, schema refinement alone cannot recover lost distinctions.

Relying on one heroic clerk or voluntary self-policing rarely fixes a blind schema, and a request that the sealing office can ignore is no safeguard. Under collective standing, a dated written notice from exposed workers, affected residents, or independent public monitors identifying an unlogged hazard or a collapsed catch-all bucket is itself the log and immediately triggers a binding certification hold. The signers' own written statement of their exposure, impact, or independent monitoring role establishes standing; refusal or delay by the sealing office or operator never blocks standing or postpones the hold, and neither can unilaterally narrow, rewrite, or dismiss the notice.

Once a notice opens a hold, three ordered mathematical update paths govern how the question inventory responds:

- **Extend the universe ($\Omega \subsetneq \Omega'$):** whenever any named hazard or split component falls outside $\Omega$, universe extension takes priority even if the same notice also names subsets inside $\Omega$. Keep $\Omega$ and every prior event in $\mathcal{F}$ inside $\Omega'$ so the trace on $\Omega$ preserves every earlier question, then generate the smallest $\sigma$-algebra $\mathcal{F}'$ on $\Omega'$ containing $\mathcal{F}$ and all named events from the notice.
- **Refine the inventory ($\mathcal{F} \subsetneq \mathcal{F}'$):** if every named item lies inside $\Omega$ and at least one named subset is missing from $\mathcal{F}$, generate the smallest $\sigma$-algebra $\mathcal{F}'$ on $\Omega$ containing $\mathcal{F}$ and those named subsets.
- **Keep the inventory unchanged ($\mathcal{F}' = \mathcal{F}$):** if every named item already belongs to $\mathcal{F}$, adjoining them leaves the $\sigma$-algebra unchanged, so the notice enforces separate operational tracking and reporting without claiming a finer $\sigma$-algebra.

While the hold stays open, every operational all-clear certificate and every earlier zero-incident certificate is void as an operational clearance, and no new all-clear or zero-incident certificate may be issued. No earlier count or collapsed archive record may be cited to clear operations, weaken protections, cut or refuse added staff or resources, or penalize any filer or worker. Lifting a present hold clears only the noticed current hazard; it never erases a past incident (such as a miscoded derailment) and never certifies a historical window that lacked independently reconciled, uncollapsed records.

Lifting a present certification hold requires two conditions together: every named hazard and split catch-all component is entered and separately tracked, and each named physical condition is verified on the ground to have ended. Opening a code or administrative stub never lifts the hold on its own, and the sealing office and operator can never certify their own clearance. Every original signer of the notice (exposed worker, affected resident, or independent public monitor) is a required confirmer of cessation: an empty confirmer set never lifts a hold, and neither the office nor the operator may declare any signer inapplicable. Confirming cessation requires unconditioned, threat-free plain-word confirmation from every original signer based on direct ground observation; any confirmation drafted, requested, or conditioned by the office or operator (including any link to pay, hours, or scheduling) is void.

Together, these rules keep the archive honest without turning mathematics into paperwork: existing physical protections stay locked in force through any dispute or system failure, verified harm records cannot be erased by an office rewrite, and administrative steps never delay immediate physical protection on the ground. Detailed operational protocols for sealed-evidence custody, board outages, incentive capture, institutions, and reflexivity belong to the governance chapters ([Chapter 40](40-institution-incentive-metric.md), [Chapter 49](49-moral-luck-apt-agency-institutions.md), and [Chapter 50](50-methodological-families-reflexivity.md)). Here in Part II, the structural lesson is simple: an event missing from $\mathcal{F}$ is never evidence of safety, and no formula can recover distinctions the archive threw away.

A set inventory fixes which events can appear as rows in an archive, yet rows are rarely independent and rarely measured on equal-spaced rulers. When multiple rows share a clinic, a sensor, or an ordinal rating scale, their structure lives in the relations connecting pairs of items.

## 2. Relations: Equivalence and Order

A health ministry reviews blood-pressure readings from several rural clinics alongside patient service ratings on a five-point ordinal scale ($1 = \text{poor}$ to $5 = \text{excellent}$). Its report makes two classic mistakes. First, it treats every patient row as completely independent, ignoring that patients inside the same clinic share staff, protocols, and cuff calibration. Second, it treats a small bump in mean satisfaction score as a proportional gain in clinical care.

The first error ignores an **equivalence relation** that groups rows into shared material buckets. The second mistakes an **order relation** for an equal-spaced ruler. Both live inside the same mathematical object.

A **binary relation** $R$ on a set $S$ is simply a subset of ordered pairs $S \times S$. We write $a \sim b$ or $a \le b$ whenever the pair $(a, b)$ belongs to $R$. Two families of relations organize almost all empirical records: grouping into non-overlapping buckets and ranking by order.

An **equivalence relation** sorts items into clean, non-overlapping buckets using three rules:

- **Reflexive:** every element matches itself ($a \sim a$).
- **Symmetric:** matching works both ways ($a \sim b \implies b \sim a$).
- **Transitive:** matches chain cleanly ($a \sim b \text{ and } b \sim c \implies a \sim c$).

Test those rules on a four-patient set $S = \lbrace p\_1, p\_2, p\_3, p\_4 \rbrace$, where each patient visits exactly one clinic: $p\_1$ and $p\_2$ visit North Clinic, while $p\_3$ and $p\_4$ visit South Clinic. Defining $a \sim b$ to mean "visited the same clinic" satisfies all three rules and splits $S$ into two disjoint **equivalence classes**: $[p\_1] = \lbrace p\_1, p\_2 \rbrace$ and $[p\_3] = \lbrace p\_3, p\_4 \rbrace$. By the fundamental theorem of equivalence relations, every equivalence relation partitions $S$ into non-overlapping buckets $[a] = \lbrace x \in S : x \sim a \rbrace$.

To see why all three rules matter, try a counterexample: define $a \sim b$ to mean "lives within five kilometers of". Every person lives within five kilometers of themselves (reflexive), and distance works both ways (symmetric). Yet if Ana lives four kilometers from Bruno and Bruno lives four kilometers from Carla, Ana can live eight kilometers from Carla, breaking transitivity. Overlapping circles cannot partition a map into disjoint buckets.

In the world, shared clinic, district, or sensor buckets flag possible statistical dependence rather than independent draws. For a mean taken within one bucket whose items share positive net covariance, or a pooled mean across buckets whose net covariance across all pairs entering the mean is positive (for instance when within-bucket covariance is positive and between-bucket covariance is zero), precision shrinks relative to independent rows with the same marginal variances; negative within-bucket or cross-bucket covariance can offset or reverse that effect, so the direction and size of any dependence effect cannot be inferred from equivalence buckets alone.

Inside an archive, relational databases use the same bucket geometry through **functional dependencies** (Codd 1970). In a clinic table with columns `(Patient ID, Clinic, Clinic Director)`, grouping rows by the determinant attribute `Clinic` forms equivalence classes $[r]\_X$ where every row in the North Clinic bucket must carry the same director (`Clinic` $\to$ `Clinic Director`), preventing contradictory duplicate facts, whereas a candidate key like `Patient ID` puts each row into its own singleton bucket of size one.

Rankings obey a different grammar. A **preorder** is reflexive ($a \le a$) and transitive ($a \le b \text{ and } b \le c \implies a \le c$), while allowing ties. If two distinct patients $a \ne b$ both rate a clinic `3`, then $a \le b$ and $b \le a$ hold together. Merging tied items into equivalence buckets yields a **partial order**, where mutual ranking forces equality ($a \le b \text{ and } b \le a \implies a = b$, called **antisymmetry**).

A concrete three-element check separates ordinal rankings from cardinal numbers. Suppose three clinic ratings satisfy $1 < 2 < 3$. Relabel them by the strictly increasing rule $1 \mapsto 1$, $2 \mapsto 10$, and $3 \mapsto 100$. Every order comparison (*worse*, *equal*, *better*) stays identical ($1 < 10 < 100$), and the original midpoint between $1$ and $3$ was $2$ (which maps to $10$). Yet the arithmetic mean of the relabeled endpoints is $(1 + 100)/2 = 50.5$, nowhere near $10$.

Order alone defines no interval distance and no arithmetic mean; on a general partial order, no arithmetic mean need even be defined. Ordinal total (or weak) orders survive any strictly increasing real relabeling. For a general partial order, preserving both order comparisons and incomparability requires an **order embedding** ($a \le b \iff g(a) \le g(b)$, an order isomorphism onto its image $g(S)$, even when $g$ is not onto the entire target set), whereas preserving incomparability alone is strictly weaker.

On numerical labels, special positive affine recodings such as $g(x) = 2x + 1$ commute with averaging, and a nonlinear recoding such as $g(x) = x^3$ can still preserve the mean on a symmetric pair like $(-1, 1)$ while failing on $(0, 2)$ (where $g(1) = 1$, yet the mean of $g(0) = 0$ and $g(2) = 8$ is $4$). Because ordinal scales do not restrict admissible relabelings to positive affine maps, arithmetic averaging fails to commute across all admissible recodings (Stevens 1946; Krantz, Luce, Suppes & Tversky 1971).

Nor must a partial order force every pair onto one line. On the real numbers, every pair satisfies $x \le y$ or $y \le x$ (a **total order**). By contrast, picture three skills in a training curriculum: *arithmetic*, *algebra*, and *writing*. Arithmetic precedes algebra ($\text{arithmetic} \le \text{algebra}$), while writing sits neither before nor after algebra; they are **incomparable**.

Market-style scorecards routinely compress distinct collective conditions (such as staffing safety, diagnostic accuracy, and rural access) into one manipulable composite average so budgets can be trimmed or facilities closed whenever that score looks tidy while material shortfalls worsen. Because order carries no invariant average, any institutional decision or action is void whenever an ordinal average, weighted sum, or single linear leaderboard of ordinal ranks enters as an input, a stated reason, or a displayed justification, even when another reason is also given. That bar applies regardless of label, including budget, staffing, safety, access, or facility consolidation or closure; each distinct material condition must remain separately visible on its own scale.

Formal classification adds one more distinction (**mereology**, the study of parts and wholes) alongside membership and kinds:

- **Instance membership ($x \in C$):** a concrete individual belongs to a class (North Clinic is a rural clinic). Between typed individuals and classes, chaining membership across levels is ill-typed; in general untyped set theory, $\in$ is neither reflexive (under regularity) nor transitive in general (even though restricted domains such as $\lbrace \emptyset \rbrace$ can make membership vacuously transitive).
- **Taxonomic subsumption (`is_a`, $C\_1 \subseteq C\_2$):** every member of a narrower kind belongs to a broader kind (every rural clinic `is_a` health facility, so North Clinic is a health facility). On class extensions (sets of members), subsumption is a partial order supporting upward inheritance; distinct category names sharing the same extension form a preorder until quotiented by co-extensionality.
- **Mereological parthood (`part_of`, $\le\_{\mathrm{part}}$):** a component sits inside a larger whole (a blood-pressure cuff `part_of` North Clinic, or a brake fault `part_of` a train derailment).

Parthood $\le\_{\mathrm{part}}$ is a partial order (reflexive, antisymmetric, and transitive) that links compatible sorts (physical objects inside physical objects, or events inside events) without reducing a living clinic to a bare bag of hardware. Parthood `part_of` does not by itself make a component a subtype (`is_a`): because every cuff belongs to a clinic and every clinic `is_a` health facility, a cuff is `part_of` a health facility, *not* a health facility; likewise, a brake fault `part_of` a derailment is not itself a derailment.

Formally, lift individual parthood $\le\_{\mathrm{part}}$ to classes via existential parthood (every instance of class $A$ is $\le\_{\mathrm{part}}$ some instance of class $B$). Then `A part_of B` followed by `B is_a C` entails `A part_of C`, without by itself entailing `A is_a C` (though both relations can hold together when class $C$ contains both the parts and their wholes), just as `A is_a B` followed by `B part_of C` preserves existential parthood. Mixing parthood with kind-inclusion corrupts how categories are framed and how denominators are counted before analysis even starts.

Equivalence buckets, partial orders, and parthood describe relationships inside one world or inside one table. Still unanswered is what survives when a recording pipeline maps world states onto archive codes.

## 3. Functions as Measurement and Recording Pipelines

An administrative intake form offers five checkboxes for cause of failure. Every unusual field report that misses the first four boxes gets dumped into box five (`"other"`). Once the form saves, no downstream analyst can unpack `"other"` back into the distinct physical faults that produced it. That irreversible compression is what happens when a recording pipeline fails to keep distinct inputs apart.

A **function** $f : A \to B$ assigns *every* input element $a \in A$ to *exactly one* output $f(a) \in B$. Leaving a required input blank or assigning two conflicting codes to the same input breaks the definition of a function before any later property can be tested. We call $A$ the **domain**, $B$ the **codomain**, and the subset of outputs actually reached, $f(A) = \lbrace f(a) : a \in A \rbrace \subseteq B$, the **image** (or range).

Three structural properties decide whether an analyst can recover inputs from outputs. Each answers one plain question on a tiny finite map:

- **Injective (one-to-one):** do distinct inputs stay apart? Formally, $f(a\_1) = f(a\_2) \implies a\_1 = a\_2$. Let $A = \lbrace 1, 2, 3 \rbrace$ and $B = \lbrace x, y, z, w \rbrace$ with $1 \mapsto x$, $2 \mapsto y$, and $3 \mapsto z$. Seeing $y$ tells you uniquely that the input was $2$, even though code $w$ stayed unused.
- **Surjective (onto):** is every output code used? Formally, $f(A) = B$. Let $A = \lbrace 1, 2, 3, 4 \rbrace$ and $B = \lbrace x, y, z \rbrace$ with $1 \mapsto x$, $2 \mapsto y$, $3 \mapsto z$, and $4 \mapsto z$. Every bucket is used, yet seeing $z$ cannot separate $3$ from $4$.
- **Bijective (reversible):** can the arrow run backward uniquely? Both injective and surjective. Let $A = \lbrace 1, 2, 3 \rbrace$ and $B = \lbrace x, y, z \rbrace$ with $1 \mapsto x$, $2 \mapsto y$, and $3 \mapsto z$. Only a bijection admits a clean two-sided inverse $f^{-1} : B \to A$ mapping $x \mapsto 1$, $y \mapsto 2$, and $z \mapsto 3$.

Measurement is a map $m : \mathcal{W} \to \mathcal{A}$ taking latent world states $\mathcal{W}$ into archive records $\mathcal{A}$. Two distinct gaps can occur in practice: some archive codes in $\mathcal{A}$ may match no world state (failing surjectivity), while several distinct world states in $\mathcal{W}$ may map to one shared archive code $y$ (failing injectivity).

For any archive code $y \in \mathcal{A}$, its **fiber** is the set of all world states that map to it, $m^{-1}(y) = \lbrace w \in \mathcal{W} : m(w) = y \rbrace$. Whenever multiple distinct states collide on one code, that fiber holds more than one element: in our surjective toy map above, $m^{-1}(z) = \lbrace 3, 4 \rbrace$, and on the five-checkbox intake form, $m^{-1}(\text{"other"}) = \lbrace \text{brake failure}, \text{rail crack}, \text{signal fault} \rbrace$.

Picking one favorite cause out of $m^{-1}(y)$ manufactures fake precision. Instead, Charles Manski's (1990) **partial identification** keeps the entire compatible fiber in view, reporting the bounds that the data place on an expectation rather than one invented point estimate. Nor do Codd's (1970) single-valued database keys restore injectivity: giving every incident row a unique key prevents duplicate row IDs, yet still lets one `"other"` code collapse three distinct physical failures.

Real reporting chains compose several stages in sequence, written right to left as $(f\_k \circ f\_{k-1} \circ \cdots \circ f\_1)(x)$, where $f\_1$ acts first, $f\_2$ acts on $f\_1(x)$, and so on. Composition stays injective **if** every stage is injective, and **only if** $f\_1$ is injective and each later stage $f\_j$ stays injective on the upstream image $(f\_{j-1} \circ \cdots \circ f\_1)(A)$.

Once stage $f\_1$ merges two distinct inputs $a\_1 \ne a\_2$ into the same intermediate code $b$, stage $f\_2$ sees only $b$ and can never split them again. Conversely, if $f\_1$ is already injective and $f\_2$ collides only on unused codes outside $f\_1(A)$ (separating every pair of reachable codes in $f\_1(A)$), the combined chain $f\_2 \circ f\_1$ still keeps every real input distinct.

Early coarsening destroys recoverability whenever it creates collisions across reachable inputs without preserving side evidence. Grouping readings into wide bins prevents un-binning whenever two distinct reachable values fall into the same bin (by contrast, if reachable values such as $1$ and $11$ land in different bins, even wide bins remain injective on that two-element set).

Capping recorded values at an upper ceiling $K < y\_{\max}$ collapses every value above $K$ onto $K$. Under a cap $K = 10$, compare two worlds that both put half their readings uniformly on $[0, 10]$ and the other half above $10$, spread uniformly over $[10, 11]$ in one world and over $[10, 12]$ in the other. Both yield the exact same attainable output set $[0, 10]$ and the exact same clipped observation distribution (half uniform on $[0, 10]$ and half piled at $10$), so without side information no downstream algebra can identify $y\_{\max}$ from the capped record alone.

By contrast, Stochology builds architectural safeguards as bijections: mapping seven guard checks one-to-one and onto the seven transits of the `(World, Archive, Institution)` loop ensures no crossing stays unguarded. Preserving raw, uncollapsed records under shared institutional custody prevents any operator from quietly coarsening upstream categories before workers or public auditors inspect the evidence.

Sets define what can be distinguished, relations preserve grouping and order, and functions govern what survives recording. Together, those three structures fix the base grammar for probability and for the multilayer count of this book.

## 4. Why sets and maps come first

Probability, expectation, and predictive modeling all build directly on these three primitives. A probability space assigns a **probability measure** $\mathbb{P}$ on a $\sigma$-algebra $\mathcal{F}$ normalized to total mass $\mathbb{P}(\Omega) = 1$; using a $\sigma$-algebra rather than a finite-union set algebra guarantees that **every** countable union of events (and the limit events built from them) stays inside $\mathcal{F}$ instead of dropping out of the inventory ([Chapter 15](15-probability-as-a-measure.md)). Expectation is the integral of a measurable random variable against that probability measure when that integral is defined (measurability alone does not guarantee existence, and a finite expectation requires integrability; [Chapter 13](13-integrals-and-accumulation.md) states the positive- and negative-part test), and a predictive model approximates a recording map across non-substitutable epistemic, vital, and governance margins.

### Thirty-five triples across seven check sites

Seven check sites, derived from the six ordered crossings plus loop-wide closure of the three-plane `(World, Archive, Institution)` circuit, combine in triples across the multilayer architecture. The counting arithmetic follows straight from finite sets.

How many three-element subsets can you pick from $n$ distinct items without caring about order, written $\binom{n}{3}$? Test a four-item set $\lbrace a, b, c, d \rbrace$ by hand: the subsets of size three are $\lbrace a, b, c \rbrace$, $\lbrace a, b, d \rbrace$, $\lbrace a, c, d \rbrace$, and $\lbrace b, c, d \rbrace$, giving $\binom{4}{3} = 4$. With $n = 7$ items, the general formula $\binom{n}{3} = \frac{n(n - 1)(n - 2)}{3 \times 2 \times 1}$ gives:

$$\binom{7}{3} = \frac{7 \times 6 \times 5}{3 \times 2 \times 1} = 35.$$

Pairing each of the seven primary strata $s \in \mathcal{S}$ with all thirty-five unordered triples $\tau \in \binom{\mathcal{T}}{3}$ repeats the full thirty-five-triple space inside every stratum, forming the $7 \times 35 = 245$ orthogonal product $\mathcal{M} = \mathcal{S} \times \binom{\mathcal{T}}{3}$.

Inside each stratum, the Part V exposure-regime map specified in [Appendix B](appendix-b-architecture-verification.md) assigns every pair $(s, \tau)$ to one of five nonempty exposure regimes $r(s, \tau) \in \lbrace \mathrm{R1}, \mathrm{R2}, \mathrm{R3}, \mathrm{R4}, \mathrm{R5} \rbrace$ with per-stratum fiber sizes $12 + 9 + 9 + 4 + 1 = 35$ (a structural classification, not an implication of factoring $35 = 7 \times 5$). Projecting $(s, \tau) \mapsto \bigl(s, r(s, \tau)\bigr)$ maps all $245$ configurations onto thirty-five canonical quotient chapters (`S1R1`–`S7R5`), five per stratum.

Purely arithmetically, we can check which integer $n \ge 3$ makes the triple count $\binom{n}{3}$ equal to $5n$. Canceling $n > 0$ from both sides yields a quadratic equation:

$$\frac{n(n - 1)(n - 2)}{6} = 5n \iff (n - 1)(n - 2) = 30 \iff n^2 - 3n - 28 = 0 \iff (n - 7)(n + 4) = 0.$$

Its unique positive integer root is $n = 7$ (since $n = -4 \notin \mathbb{N}$). The ratio $b(n) = \binom{n}{3}/n = (n - 1)(n - 2)/6$ increases strictly at every step:

$$b(n + 1) - b(n) = \frac{n(n - 1) - (n - 1)(n - 2)}{6} = \frac{2(n - 1)}{6} = \frac{n - 1}{3} > 0 \quad (n \ge 3).$$

Evaluating at consecutive integers gives $b(6) = 10/3$, $b(7) = 5$, and $b(8) = 7$, so the ratio equals $5$ only at $n = 7$.

Repeating the full thirty-five-triple space across seven strata anchored at designated primary sites, and projecting each stratum onto five exposure regimes, is an architectural convention, not a derived theorem. The seven sites themselves come solely from the six ordered crossings and loop-wide closure of the three-plane circuit, never from this combinatorial arithmetic.

### When formalisation does not pay

> **Where the model breaks in practice (Domain boundary):** Heavy set notation is unnecessary when $\Omega$ is finite, small, already resolved down to single outcomes ($\mathcal{F} = 2^\Omega$ with no coarse buckets or omissions), and every hazard is tracked operationally. Often, however, an intake form builds a coarse algebra $\mathcal{F} \subsetneq 2^\Omega$ or omits hazards outside $\Omega$, as in the six-code dispatch screen above. Explicit set structure then keeps unlogged complements visible and guides $\sigma$-algebra refinement ($\mathcal{F} \subsetneq \mathcal{F}'$) or universe extension ($\Omega \subsetneq \Omega'$) on new records (and on past rows whenever uncollapsed evidence was preserved). Where $\mathcal{F} = 2^\Omega$ truly holds, measurability is automatic and enforcement attention belongs to operational tracking.

### Practice audit

> **Practice audit (no answer key):** Identify the concrete hazards, failures, or material conditions your team faces on the ground (**World**), then inspect the drop-down menu, incident taxonomy, or intake table that logs them (**Archive**). Which distinct real-world causes stay unlogged or collapse into one shared fiber $m^{-1}(y)$ such as `"other"`, and which fields average ordinal ranks or confuse `part_of` components with `is_a` kinds? What collective standing and immediate binding certification hold let exposed workers, residents, or independent monitors enforce separate tracking, refine $\mathcal{F} \subsetneq \mathcal{F}'$, or extend $\Omega \subsetneq \Omega'$ whenever an unlogged hazard, an untracked event, or a collapsed multi-event fiber like `"other"` appears (**Institution**)?

## Bridge

Sets, equivalence partitions, partial orders, and non-injective recording maps fix the grammar of what an archive can distinguish before any numerical measurement begins. Turning those ordered spaces into quantitative guarantees requires knowing how the real line fills rational gaps, how suprema and infima bound open sets, and how finite-precision arithmetic preserves enclosures. [Numbers, Order, and Bounds](10-numbers-order-bounds.md) constructs completeness, supremum and infimum bounds, and interval arithmetic.
