# Appendix B — The Grammar of Aim and the Multilayer Architecture

<figure class="stoch-figure stoch-logo-figure">
  <svg xmlns="http://www.w3.org/2000/svg" width="800" height="132" viewBox="0 0 800 132" fill="none" role="img" aria-label="Stochology Appendix B — The Grammar of Aim and the Multilayer Architecture">
  <defs>
    <linearGradient id="apb-ring" x1="2" y1="78" x2="386" y2="78" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)"/>
      <stop offset="38%" stop-color="var(--logo-blue, #2563eb)"/>
      <stop offset="68%" stop-color="var(--logo-gold, #f59e0b)"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)"/>
    </linearGradient>
    <radialGradient id="apb-glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fbbf24" stop-opacity="0.24"/>
      <stop offset="48%" stop-color="#38bdf8" stop-opacity="0.14"/>
      <stop offset="80%" stop-color="#e11d48" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#090e1a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="apb-triad-stroke" x1="18" y1="24" x2="110" y2="104" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.85"/>
      <stop offset="50%" stop-color="var(--logo-gold, #f59e0b)" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.85"/>
    </linearGradient>
    <linearGradient id="apb-fill" x1="22" y1="30" x2="106" y2="98" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-green, #10b981)" stop-opacity="0.26"/>
      <stop offset="48%" stop-color="var(--logo-blue, #2563eb)" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="var(--logo-crimson, #e11d48)" stop-opacity="0.26"/>
    </linearGradient>
    <linearGradient id="apb-ink-curve" x1="20" y1="66" x2="108" y2="66" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="var(--logo-ink, #0f172a)"/>
      <stop offset="50%" stop-color="var(--logo-sub, #1d4ed8)"/>
      <stop offset="100%" stop-color="var(--logo-ink, #0f172a)"/>
    </linearGradient>
    <radialGradient id="apb-pupil" cx="45%" cy="42%" r="58%">
      <stop offset="0%" stop-color="#020617"/>
      <stop offset="68%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#475569"/>
    </radialGradient>
    <linearGradient id="apb-gold-mira" x1="54" y1="48" x2="84" y2="82" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="45%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </linearGradient>
    <radialGradient id="apb-gold-core" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="35%" stop-color="#e2e8f0"/>
      <stop offset="100%" stop-color="#94a3b8"/>
    </radialGradient>
    <radialGradient id="apb-node-well" cx="38%" cy="35%" r="65%">
      <stop offset="0%" stop-color="var(--logo-well-hi, var(--elevated-bg, #ffffff))"/>
      <stop offset="100%" stop-color="var(--logo-node-bg, #e2e8f0)"/>
    </radialGradient>
    <linearGradient id="apb-ring-epi" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="50%" stop-color="#2563eb"/>
      <stop offset="100%" stop-color="#1e3a8a"/>
    </linearGradient>
    <radialGradient id="apb-core-epi" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="45%" stop-color="#3b82f6"/>
      <stop offset="100%" stop-color="#1d4ed8"/>
    </radialGradient>
    <linearGradient id="apb-ring-vital" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#6ee7b7"/>
      <stop offset="50%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#065f46"/>
    </linearGradient>
    <radialGradient id="apb-core-vital" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#a7f3d0"/>
      <stop offset="45%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#047857"/>
    </radialGradient>
    <linearGradient id="apb-ring-gov" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fda4af"/>
      <stop offset="50%" stop-color="#e11d48"/>
      <stop offset="100%" stop-color="#881337"/>
    </linearGradient>
    <radialGradient id="apb-core-gov" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#fecdd3"/>
      <stop offset="45%" stop-color="#f43f5e"/>
      <stop offset="100%" stop-color="#be123c"/>
    </radialGradient>
  </defs>
  <g>
    <circle cx="64" cy="66" r="48" fill="url(#apb-glow)"/>
    <circle cx="64" cy="66" r="44" fill="none" stroke="var(--logo-ticks, #64748b)" stroke-width="1.2" stroke-dasharray="3 2.5" stroke-opacity="0.45"/>
    <polygon points="64,22 102,44 102,88 64,110 26,88 26,44" fill="url(#apb-fill)" stroke="url(#apb-triad-stroke)" stroke-width="2.4" stroke-linejoin="round"/>
    <circle cx="64" cy="66" r="24" fill="none" stroke="var(--logo-green, #10b981)" stroke-width="1.6" stroke-dasharray="3.5 2.5" stroke-opacity="0.80"/>
    <polygon points="26,44 102,44 64,110" fill="none" stroke="url(#apb-ink-curve)" stroke-width="1.4" stroke-dasharray="3 2" stroke-opacity="0.6" stroke-linejoin="round"/>
    <circle cx="64.00" cy="22.00" r="3.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.55"/>
    <circle cx="102.00" cy="88.00" r="3.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.55"/>
    <circle cx="26.00" cy="88.00" r="3.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.55"/>
    <circle cx="26.00" cy="44.00" r="7.0" fill="url(#apb-node-well)" stroke="url(#apb-ring-epi)" stroke-width="2.5"/>
    <circle cx="26.00" cy="44.00" r="3.0" fill="url(#apb-core-epi)"/>
    <circle cx="102.00" cy="44.00" r="7.0" fill="url(#apb-node-well)" stroke="url(#apb-ring-vital)" stroke-width="2.5"/>
    <circle cx="102.00" cy="44.00" r="3.0" fill="url(#apb-core-vital)"/>
    <circle cx="64.00" cy="110.00" r="7.0" fill="url(#apb-node-well)" stroke="url(#apb-ring-gov)" stroke-width="2.5"/>
    <circle cx="64.00" cy="110.00" r="3.0" fill="url(#apb-core-gov)"/>
    <g id="apb-reticle">
      <circle cx="64.00" cy="66.00" r="7.13" fill="url(#apb-gold-core)"/>
      <circle cx="64.00" cy="66.00" r="3.97" fill="url(#apb-gold-mira)" stroke="#334155" stroke-width="0.99"/>
      <circle cx="64.00" cy="66.00" r="2.17" fill="url(#apb-pupil)"/>
      <circle cx="62.76" cy="64.76" r="0.99" fill="#ffffff"/>
      <circle cx="65.18" cy="67.18" r="0.43" fill="#ffffff" fill-opacity="0.72"/>
    </g>
  </g>
  <g transform="translate(148, 0)">
    <text x="2" y="27" fill="var(--logo-sub, #1d4ed8)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.2">STOCHOLOGY · TECHNICAL REFERENCE</text>
    <text x="498" y="27" text-anchor="end" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.5" font-weight="700" letter-spacing="1.0">APPENDIX B · GRAMMAR &amp; VERIFICATION</text>
    <text x="0" y="59" fill="var(--logo-ink, #0f172a)" font-family="system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif" font-size="13.8" font-weight="800" letter-spacing="0.40">THE GRAMMAR OF AIM AND THE MULTILAYER ARCHITECTURE</text>
    <line x1="2" y1="78" x2="384" y2="78" stroke="url(#apb-ring)" stroke-width="1.6" stroke-opacity="0.82"/>
    <circle cx="400" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="415" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-blue, #2563eb)" stroke-width="2.0"/>
    <circle cx="415" cy="78" r="1.6" fill="var(--logo-blue, #2563eb)"/>
    <circle cx="430" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="445" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="460" cy="78" r="3.8" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-green, #10b981)" stroke-width="2.0"/>
    <circle cx="460" cy="78" r="1.6" fill="var(--logo-green, #10b981)"/>
    <circle cx="475" cy="78" r="2.0" fill="var(--logo-ticks, #64748b)" fill-opacity="0.42"/>
    <circle cx="490" cy="78" r="6.2" stroke="var(--logo-gold, #f59e0b)" stroke-width="1.5" stroke-dasharray="2.2 1.6"/>
    <circle cx="490" cy="78" r="4.0" fill="var(--logo-node-bg, #e2e8f0)" stroke="var(--logo-crimson, #e11d48)" stroke-width="2.2"/>
    <circle cx="490" cy="78" r="1.8" fill="var(--logo-gold, #f59e0b)"/>
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">GRAMMAR OF AIM · SEVEN GUARD SITES · 40 QUOTIENTS (280 CONFIGS = 35 META + 245 INTRA)</text>
  </g>
  </svg>
</figure>

The formal syntax layer for trajectory admissibility and the combinatorial layer indexing $280$ configurations ($35$ dual stratum-triples in `Stratum 0` across five meta-quotients plus $245$ stratum-triple configurations across seven strata and thirty-five canonical quotient chapters) appear below; conceptual and empirical arguments sit in the main chapters and govern wherever an appendix and a chapter disagree; closed-form operators sit in [Appendix A](appendix-a-mathematics.md) and vocabulary in [Appendix E](appendix-e-lexicon.md).

---

## B.1 The Grammar of Aim — Syntax Layer and Acceptance Predicate

The grammar operates transversally over trajectories: lexicon, productions, and predicate sit across the whole circuit rather than any single plane or stage.

The grammar owns **syntax and acceptance, never dynamics**. Its lexicon is three planes, the three axes of the Nuclear Triad, and the **seven guard sites**, one per constitutive tension, partitioned $3/2/2$ over $(S\_{\mathrm{epi}}, S\_{\mathrm{vital}}, S\_{\mathrm{gov}})$. A step of the loop is a **shot**: a control tape (*télos*) paired with a contingency tape (*skopós*). A guarded trajectory is a **sentence**, sealed over an append-only record: a derivation cannot be revised after its verdict and still presented as the same derivation.

The predicate evaluates five non-commuting stages (after a static pre-stage axis-compatibility check) and returns one of four verdicts. On a single step, strict stage precedence yields: `Unparsable` (quarantine for structural, budget, threshold-invariant, reopening, coverage, or finiteness faults in Stages one through three, as well as missing or fold-incoherent declarations in Stages four and five, naming the defect), `Collapse` (Stage four breach, carrying proposition, site, and step), `Boundary` (Stage five clearance inside the near-critical band, naming weakest site and margin), and `Interior` (full clearance above the band). Across a multi-step trajectory sentence, Pass one enforces Stages one through three across all steps so structural, coverage, or finiteness `Unparsable` faults anywhere in the trace strictly preempt every step, whereas Pass two evaluates Stages four and five step by step, halting at the earliest Stage-four or Stage-five `Unparsable` (`Skeleton`) or `Collapse`. `Collapse` inherits the Triad's $2^3 = 8$-cell boolean cube (specifically its $2^3 - 1 = 7$ non-empty breach cells, with $(0, 0, 0)$ corresponding to zero-breach `Boundary` or `Interior`), while `Unparsable` prevents unparsed, non-finite, or unguarded traces from masquerading as physical catastrophes. Importantly, the five-stage predicate governs static syntax and sealed-tape acceptance only and is **blind to live clocks and alarms**; during live operation, `Regime III-B` (Algedonic Halt) preempts `Regime III-A` and `CounterInductiveReopen`, releasing only pre-escrowed defensive buffers $B\_{\mathrm{def}}$ while engaging persistent non-expiring one-way $T\_7$ halt latches ([Ch. 102](102-the-hijacked-kairos-and-exception.md), [Ch. 104](104-unsealing-the-vault-after-impact.md)).

Two generative regimes read the same productions in opposite directions: exhaustive enumeration over the finite guard grid interrogates coverage of the language, while the shortest single-site counterexample interrogates the declared thresholds before field study begins.

**The productions.** The skeleton grammar generates guard-free trajectories, keeping syntax distinct from total guard annotation. Brackets $[X]$ denote an optional element ($\varepsilon \mid X$), and $[X\_1 \mid \dots \mid X\_k]$ denotes an optional exclusive choice ($\varepsilon \mid X\_1 \mid \dots \mid X\_k$). With $\langle\textit{Scope}\rangle$ and finite real $\langle\textit{Scalar}\rangle$ terminals drawn from the step being judged:

$$\begin{aligned}
\langle\textit{Sentence}\rangle &::= \langle\textit{Framing}\rangle \langle\textit{Counting}\rangle \langle\textit{Body}\rangle \\\\
\langle\textit{Framing}\rangle &::= \texttt{frame} [\texttt{insulate} \mid \texttt{open} \mid \texttt{reopen}] [\texttt{type3}] \\\\
\langle\textit{Counting}\rangle &::= \texttt{count} \langle\textit{Interval}\rangle [\texttt{deff}] [\texttt{vintages}] \\\\
\langle\textit{Body}\rangle &::= \langle\textit{Decision}\rangle [\langle\textit{Brake}\rangle] (\langle\textit{Write}\rangle \mid \langle\textit{Read}\rangle)^{\ast} [\texttt{halt} \mid \langle\textit{Step}\rangle] \\\\
\langle\textit{Step}\rangle &::= \langle\textit{Framing}\rangle \langle\textit{Counting}\rangle \langle\textit{Body}\rangle \\\\
\langle\textit{Decision}\rangle &::= \texttt{act} \texttt{lex}(\texttt{survival}, \texttt{minimax\_regret}) \\\\
\langle\textit{Brake}\rangle &::= \texttt{brake} \texttt{tts} > \texttt{ttr} \\\\
\langle\textit{Write}\rangle &::= \texttt{write} \langle\textit{Scope}\rangle, \qquad
\langle\textit{Read}\rangle ::= \texttt{read} \langle\textit{Scope}\rangle, \qquad
\langle\textit{Interval}\rangle ::= \texttt{[}\langle\textit{Scalar}\rangle\texttt{,} \langle\textit{Scalar}\rangle\texttt{]}
\end{aligned}$$

The literal typewriter delimiters $\texttt{[}$ and $\texttt{]}$ bracket finite real endpoints $L, U \in \mathbb{R}$; admissibility $L \le U$ is checked in Stage one of the predicate rather than inside the context-free rule, so an inverted interval $L > U$ parses as a syntactic interval token and quarantines as `Unparsable` (`Skeleton`). In plain terms, `::=` means "is written as", angle brackets $\langle\dots\rangle$ mark named building blocks, square brackets $[X]$ mark an optional piece, vertical bars $\mid$ separate alternatives, and $(\dots)^\ast$ means zero or more repeats, as in a one-step sentence such as `frame open count [0, 1] act lex(survival, minimax_regret) read archive halt`.

**Why the recursion is unambiguous and terminates.** The sole recursive non-terminal is $\langle\textit{Step}\rangle$, appearing only as the exclusive right-recursive tail $[\texttt{halt} \mid \langle\textit{Step}\rangle]$ of $\langle\textit{Body}\rangle$ after $\langle\textit{Framing}\rangle$. Mandatory clause openers ($\texttt{frame}$, $\texttt{count}$, $\texttt{act}$) and every optional or repeatable clause inside $\langle\textit{Framing}\rangle$, $\langle\textit{Counting}\rangle$, and $\langle\textit{Body}\rangle$ open with keywords disjoint from their followers ($\lbrace\texttt{insulate}, \texttt{open}, \texttt{reopen}\rbrace$, $\texttt{type3}$, $\texttt{deff}$, $\texttt{vintages}$, $\texttt{brake}$, $\lbrace\texttt{write}, \texttt{read}\rbrace$), and the step tail separates cleanly on single-token lookahead into $\texttt{halt}$ (zero trailing steps), $\texttt{frame}$ (next step), or end-of-input. The grammar is thus deterministically $\mathrm{LL}(1)$ (a left-to-right unambiguous grammar that decides each next branch by peeking at one next word): every finite $N$-step trajectory admits one right-branching parse tree terminating at $\texttt{halt}$ or end-of-input, with no post-$\texttt{halt}$ token or competing grouping. Operationally, committee latency exceeding survival time ($\tau\_{\mathrm{bureaucratic}} > \mathrm{TTS}\_{\mathrm{survival}}$, distinct from predicate threshold vector $\boldsymbol{\tau}$ below) motivates $\langle\textit{Brake}\rangle$ ($\texttt{brake} \texttt{tts} > \texttt{ttr}$) alongside survival preemption.

**No threshold lives in the grammar.** Thresholds are declared parameters of the assessment, never properties of the language; turning an acceptance threshold into a published target triggers the fourth reflexive brake.

**The predicate, in order.** For a single sealed step $\sigma\_t = (\mathbf{u}\_t, \mathbf{w}\_t, \mathbf{m}\_t)$ and declared thresholds $\boldsymbol{\tau} = (\tau\_{\mathrm{acc}}, \delta\_{\mathrm{band}})$ ([Appendix A.5](appendix-a-mathematics.md#a5-the-grammar-of-aim--syntax-layer-and-acceptance-predicate)), a static pre-stage check first verifies that whenever both a guard site $T\_j$ and a collapse proposition are declared, they belong to the same triad axis; a cross-axis site–proposition pairing is refused before Stage one as a static type mismatch (`SitePropositionMismatch`, emitting no verdict, distinct from Stage-one, Stage-four, and Stage-five `Unparsable` (`Skeleton`) verdicts). On compatible inputs, the single-step predicate $\mathcal{A}\_{\mathrm{step}}(\sigma\_t; \boldsymbol{\tau})$ runs in strict five-stage order and names each failure:

1. *Skeleton.* An empty derivation, a step missing its attested control tape, a post-$\texttt{halt}$ step, an out-of-scope write or delegation, an unauthorized read, an exceeded budget, a non-finite control-tape scalar or declared threshold ($\mathrm{NaN}, \pm\infty$ in $L, U, C\_{\mathrm{cap}}, R\_{\mathrm{res}}, \tau\_{\mathrm{acc}}, \delta\_{\mathrm{band}}$, or budget quantities), or a control tape or threshold violating a declared invariant (inverted bounds $L > U$, non-positive provisioned capacity $C\_{\mathrm{cap}} \le 0$, negative reserve $R\_{\mathrm{res}} < 0$, or non-positive frontier band width $\delta\_{\mathrm{band}} \le 0$) returns `Unparsable` naming the defect (`Skeleton` for structural or threshold-invariant faults, `BudgetExceeded` for derivation overruns). Distinct from opportunistic syntax faults, an attested counter-inductive frame reopening ($\texttt{reopen}$) returns a dedicated `CounterInductiveReopen` quarantine reason under `Unparsable` until forward bounds are re-sealed; resuming downstream requires custodian-borne escalating reopening bond $\tau\_{\mathrm{reopen}}(r\_{\mathrm{om}}) = 2^{r\_{\mathrm{om}}}\tau\_{\min} > 0$ ($r\_{\mathrm{om}}$ resetting under clean window $H\_{\mathrm{clean}}$), bankruptcy-remote ring-fenced escrow $W\_{\mathrm{reopen}} = W\_{\mathrm{escrow}} - W\_{\mathrm{claw}} \ge W\_{\mathrm{reopen},\min} > 0$ with append-only `SHA-256`/HMAC lineage chaining, an independent $k\_{\mathrm{thr}}$-of-$n\_{\mathrm{cust}}$ `FROST` quorum ($2 \le k\_{\mathrm{thr}} \le n\_{\mathrm{cust}}$; Komlo & Goldberg 2021), disjoint out-of-sample *e*-process / pre-committed combining rule / hard lifetime cap $M\_{\mathrm{life}}$, $\delta\_{\mathrm{status}} = 0$ external witness attestation, and pre-registered refutability bounds inside $C\_{\mathrm{human}}$ ([Ch. 98](98-fracturing-the-frame-before-the-seal.md), [Ch. 104](104-unsealing-the-vault-after-impact.md)). Fold-attainment coherence of a declared site, proposition, and step is checked in Stages four and five (after Stages two and four establish axial coverage and $m\_\ast$). An ill-formed input is quarantined as `Unparsable` rather than judged as a valid trajectory.
2. *Totality of the annotation.* Each triad axis $(S\_{\mathrm{epi}}, S\_{\mathrm{vital}}, S\_{\mathrm{gov}})$, partitioned $3/2/2$ across $\lbrace T\_1, T\_2, T\_3\rbrace$, $\lbrace T\_4, T\_5\rbrace$, and $\lbrace T\_6, T\_7\rbrace$, must carry at least one populated guard reading; an unguarded axis returns `Unparsable` naming the missing axial coverage (`AxialCoverage`).
3. *Finiteness.* Any non-finite margin in $\mathbf{m}\_t$ or remaining numerical step reading ($\mathrm{NaN}, \pm\infty$) returns `Unparsable` naming the non-finite margin defect (`MarginMissing`), because otherwise a missing number could silently compare false against a threshold and pass every guard it touches. A missing number must be louder than a bad one.
4. *The Leontief fold.* Axis scores $s\_a = \min\_{j \in a} m\_j$ ($a \in \lbrace\mathrm{epi}, \mathrm{vital}, \mathrm{gov}\rbrace$) fold to $m\_\ast = \min(s\_{\mathrm{epi}}, s\_{\mathrm{vital}}, s\_{\mathrm{gov}})$. If $m\_\ast < \tau\_{\mathrm{acc}}$, the predicate returns `Collapse` naming the proposition, a site $T\_j$ on a minimizing axis attaining $m\_\ast$, and step $t$ (or `Unparsable` with reason `Skeleton` if the declared site, proposition, or step is missing or the declared site sits on an axis strictly above $m\_\ast$). Only when $m\_\ast \ge \tau\_{\mathrm{acc}}$ does evaluation enter Stage five. This per-step fold over sealed margins is not the strictly *ex post* trajectory co-diagnostic $\mathcal{D}\_{\mathrm{diag}} = (M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}})$ (nor the interference-discounted $\mathcal{D}\_{\mathrm{diag}}^{\mathrm{eff}} = (\min\_a S\_a^{\mathrm{eff}}, \Theta\_{\mathrm{basin}}^{\mathrm{eff}})$ with $\Lambda\_{ab}, \lambda\_{a \to \mathrm{basin}}$, where $S\_{\mathrm{vital}}$ folds over pre-absorption steps $\mathcal{T}\_{\mathrm{pre}}$ alongside a separate structural ruin indicator; [Ch. 104](104-unsealing-the-vault-after-impact.md)): the grammar invokes the fold per step and leaves trajectory diagnosis to the retrospective level.
5. *The frontier band.* For $\delta\_{\mathrm{band}} > 0$ (validated in Stage one, and specializing under shifted margins $\tilde{m}\_j = m\_j - \tau\_j$ to $\tau\_{\mathrm{acc}} = 0$, $\delta\_{\mathrm{band}} = \tau$), if $\tau\_{\mathrm{acc}} \le m\_\ast < \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$, the predicate returns `Boundary` naming a site $T\_j$ on an axis attaining $m\_\ast$ and its margin $m\_\ast$ (or `Unparsable` with reason `Skeleton` if the declared site is missing or sits on an axis strictly above $m\_\ast$); when $m\_\ast \ge \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$, it returns `Interior` (naming no breached site or proposition).

Composed over an $N$-step trajectory sentence $\mathcal{S} = (\sigma\_1, \dots, \sigma\_N)$ ($N \ge 1$) without reading $\mathcal{D}\_{\mathrm{diag}}$ or $\mathcal{D}\_{\mathrm{diag}}^{\mathrm{eff}}$, Pass one parses the $\mathrm{LL}(1)$ skeleton and runs Stages one through three across every step $\sigma\_1, \dots, \sigma\_N$ before any step enters Stage four, returning the earliest `Unparsable` under step-major order ($t$ outer, stages one through three inner, distinguishing e.g. step-1 `MarginMissing` ahead of step-2 `Skeleton` from stage-major order) so structural, coverage, or finiteness defects anywhere in $\mathcal{S}$ strictly preempt `Collapse`. Pass two then applies Stages four and five step by step from each step's own sealed state, stopping at the earliest Stage-four or Stage-five `Unparsable` (`Skeleton`) or `Collapse`. If all $N$ steps clear Stage four without `Unparsable` or `Collapse`, the sentence returns `Boundary` citing the step-minimal near-critical margin $\min\_{1 \le t \le N} m\_{\ast, t} \in [\tau\_{\mathrm{acc}}, \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}})$ and the attaining site of the earliest minimizing step if at least one step lies in the band, and returns `Interior` only when every step satisfies $m\_{\ast, t} \ge \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$.

**Contingency, prefix, and stage non-commutation.** At every step $t$, $\mathcal{A}\_{\mathrm{step}}$ reads only the sealed control tape $\mathbf{u}\_t$, margins $\mathbf{m}\_t$, and thresholds $\boldsymbol{\tau}$, never $\mathbf{w}\_t$ (*skopós*) or unsealed history: neither an accurate hit nor prior steps alter a step verdict unless pre-sealed into $\mathbf{u}\_t$, making Antipater's separation of *télos* and *skopós* a formal invariance, and the five stages do not commute under permutation.

*Proof.* (i) *Contingency and prefix invariance:* Stages one through five inspect $\mathbf{u}\_t$ solely through attestation, finiteness, bounds, capacity, reserve, budget, and scope, and inspect $\mathbf{m}\_t$ solely for finiteness and $\min$, sealing $\mathbf{w}\_t$ unread in every verdict branch. Hence $\mathcal{A}\_{\mathrm{step}}(\mathbf{u}\_t, \mathbf{w}\_t, \mathbf{m}\_t; \boldsymbol{\tau}) = \mathcal{A}\_{\mathrm{step}}(\mathbf{u}\_t, \mathbf{w}^{\prime}\_t, \mathbf{m}\_t; \boldsymbol{\tau})$ for any $\mathbf{w}^{\prime}\_t$ (and likewise across $\mathcal{A}(\mathcal{S}; \boldsymbol{\tau})$), and two admissible transcripts sharing $(\mathbf{u}\_t, \mathbf{m}\_t)$ at step $t$ return identical verdicts regardless of prior history unless pre-recorded into $\mathbf{u}\_t$. (ii) *Stage non-commutation:* Moving Stages four and five ahead of Stage one clears attested $\texttt{reopen}$ probes as `Interior` whenever provisional margins satisfy $m\_\ast \ge \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$; moving Stage five ahead of Stage four turns a valid `Collapse` ($m\_\ast < \tau\_{\mathrm{acc}}$) into `Interior` when Stage five retains its lower guard ($\tau\_{\mathrm{acc}} \le m\_\ast < \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$, defaulting to `Interior` whenever the band condition fails), or into `Boundary` when Stage five drops its lower guard ($m\_\ast < \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$, unguarded); moving **both** Stages four and five ahead of Stage three lets $\mathrm{NaN}$ fail `<` threshold checks silently and fall through to `Interior` (moving Stage four alone ahead of Stage three still triggers Stage three's `MarginMissing`; [Ch. 97](97-sealed-bow-and-uncommuted-verdict.md)); and moving Stage three ahead of Stage two treats an empty axis ($\min \emptyset$) as a numerical singularity rather than missing axial coverage. ∎

## B.2 The Multilayer Graph — 280 Configurations, 5 Meta-Quotients, and 35 Quotient Chapters

Ahead of Strata I–VII sits **Stratum 0**, the dual meta-stratified layer $\mathcal{M}\_0 := \binom{\mathcal{S}}{3}$ of $35$ unordered stratum-triples $\lbrace S\_x, S\_y, S\_z\rbrace$ ($1 \le x < y < z \le 7$), adding **zero eighth guard sites** (`T0`/`T8` prohibited). Canonical diagonal embedding $\iota\_\Delta(\lbrace S\_x, S\_y, S\_z\rbrace) = (\lbrace S\_x, S\_y, S\_z\rbrace, \lbrace T^\ast(S\_x), T^\ast(S\_y), T^\ast(S\_z)\rbrace)$ uses the recorded stratum anchor designations (**designation recorded rather than derived**) to partition $\mathcal{M}\_0$ as `12 + 9 + 9 + 4 + 1 = 35` across five meta-quotients `S0R1`–`S0R5` (Chapters `51`–`55`), governed by the $5$-node, $4$-edge acyclic star DAG $\mathcal{G}\_{\mathrm{meta}}$ (distinct from Motter–Lai's $\mathcal{G}\_0$, rooted uniquely at `S0R1` with outgoing edges to `S0R2`–`S0R5`) and the $12$-regular dual Johnson graph $J\_{\mathcal{S}}(7, 3) \cong J\_{\mathcal{T}}(7, 3)$ ($210$ edges). Every stratum $S\_i \in \lbrace S\_1, \dots, S\_7\rbrace$ participates in exactly $15$ meta-triples and is absent from $20$ (`15/20` participation duality), while vertical emergence span $w\_{\mathrm{span}}(\lbrace S\_x, S\_y, S\_z\rbrace) := z - x$ forms the palindrome $5 + 8 + 9 + 8 + 5 = 35$.

### Table B.0a — Dual Stratum 0 Meta-Quotient Mapping (Part V, `S0R1`–`S0R5`)

| Meta-Quotient | Ch | Stratum | Map | Regime | Signatures (E,V,G) | Fiber | Span `(2,3,4,5,6)` | E2E / Contig | Chapter Focus & Induced Subgraph |
| :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| `S0R1` | 51 | `S0` | `Δ` | Trans-Triadic Keystone | `(1, 1, 1)` | `12` | `(0,2,3,4,3)` | `3 / 0` | Mediated cross-stratum circuits (`S2`, `S4`, `S5`) and $K\_3 \square K\_2 \square K\_2$ root of $\mathcal{G}\_{\mathrm{meta}}$ |
| `S0R2` | 52 | `S0` | `Δ` | Governance Axial Exposure | `(2, 1, 0), (1, 2, 0)` | `9` | `(3,3,3,0,0)` | `0 / 3` | Basal couplings lacking `S6` and `S7` ($J(5,3) \setminus \lbrace\lbrace S\_2,S\_4,S\_5\rbrace\rbrace$, 3 basal contiguous) |
| `S0R3` | 53 | `S0` | `Δ` | Vital Axial Exposure | `(2, 0, 1), (1, 0, 2)` | `9` | `(2,2,2,3,0)` | `0 / 2` | Disembodied symbolic-institutional loops lacking `S1` and `S3` (dual subgraph, 2 upper contiguous) |
| `S0R4` | 54 | `S0` | `Δ` | Epistemic Axial Exposure | `(0, 2, 1), (0, 1, 2)` | `4` | `(0,0,1,1,2)` | `2 / 0` | Blind substrate-institution collisions ($K\_4$ on $\lbrace S\_1, S\_3, S\_6, S\_7\rbrace$, always $w\_{\mathrm{span}} \ge 4$) |
| `S0R5` | 55 | `S0` | `Δ` | Pure Epistemic Concentration | `(3, 0, 0)` | `1` | `(0,1,0,0,0)` | `0 / 0` | Isolated epistemic triad $\lbrace S\_2, S\_4, S\_5\rbrace$ ($K\_1$, anchors $\lbrace T\_1, T\_2, T\_3\rbrace$, $w\_{\mathrm{span}} = 3$) |

### Table B.0b — Complete 35-Meta-Configuration Registry (`S0` · `M01`–`M35`)

| # | Meta-Quotient / Ch. | Regime | Stratum-Triple | Anchors $\iota\_\Delta$ | $w\_{\mathrm{span}}$ | Role & Trans-Stratified Mechanism |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| `M01` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S1, S2, S6}` | `{T1, T5, T6}` | `5` | Infrastructure engineering under formal models and market throughput targets. |
| `M02` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S1, S2, S7}` | `{T1, T5, T7}` | `6` | End-to-end via `S2`: technical standards and forensic metrology binding structural liability. |
| `M03` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S1, S4, S6}` | `{T2, T5, T6}` | `5` | Occupational and environmental physical hazard mediated clinically under insurance pricing. |
| `M04` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S1, S4, S7}` | `{T2, T5, T7}` | `6` | End-to-end via `S4`: toxicological and disaster physical-clinical causation in tort law. |
| `M05` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S1, S5, S6}` | `{T3, T5, T6}` | `5` | Historical disaster monitoring archives confronting asset pricing and short horizons. |
| `M06` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S1, S5, S7}` | `{T3, T5, T7}` | `6` | End-to-end via `S5`: physical evidence custody supporting intergenerational accountability. |
| `M07` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S2, S3, S6}` | `{T1, T4, T6}` | `4` | Bioeconomic modeling and commercial genomics under biological tail risk and patent incentives. |
| `M08` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S2, S3, S7}` | `{T1, T4, T7}` | `5` | Binding biosafety rules, formal taxonomy, and statutory release gates over living systems. |
| `M09` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S3, S4, S6}` | `{T2, T4, T6}` | `3` | Biomedical research, drugs, and outbreak surveillance between biology and market incentives. |
| `M10` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S3, S4, S7}` | `{T2, T4, T7}` | `4` | Bioethics, quarantine statutes, and malpractice binding living vulnerability to legal duty. |
| `M11` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S3, S5, S6}` | `{T3, T4, T6}` | `3` | Biobanks, museum collections, and ecological archives mediating commercial extraction. |
| `M12` | [`S0R1` · Ch. 51](51-s0-r1-meta-keystones.md) | `R1 (1,1,1)` | `{S3, S5, S7}` | `{T3, T4, T7}` | `4` | Ecological heritage, extinction records, and community data sovereignty in law. |
| `M13` | [`S0R2` · Ch. 52](52-s0-r2-meta-governance-exposure.md) | `R2 (2,1,0)` | `{S1, S2, S4}` | `{T1, T2, T5}` | `3` | Diagnostic physics, instrumentation, and ergonomics lacking deployment governance. |
| `M14` | [`S0R2` · Ch. 52](52-s0-r2-meta-governance-exposure.md) | `R2 (2,1,0)` | `{S1, S2, S5}` | `{T1, T3, T5}` | `4` | Geophysical reanalysis archives lacking governance over downstream citation and use. |
| `M15` | [`S0R2` · Ch. 52](52-s0-r2-meta-governance-exposure.md) | `R2 (2,1,0)` | `{S1, S4, S5}` | `{T2, T3, T5}` | `4` | Retrospective environmental epidemiology lacking statutory remediation authority. |
| `M16` | [`S0R2` · Ch. 52](52-s0-r2-meta-governance-exposure.md) | `R2 (2,1,0)` | `{S2, S3, S4}` | `{T1, T2, T4}` | `2` | Contiguous basal triad: systems biology and preclinical evaluation without conflict enforcement. |
| `M17` | [`S0R2` · Ch. 52](52-s0-r2-meta-governance-exposure.md) | `R2 (2,1,0)` | `{S2, S3, S5}` | `{T1, T3, T4}` | `3` | Phylogenetic systematics and taxonomy databases exposed to synonym drift and capture. |
| `M18` | [`S0R2` · Ch. 52](52-s0-r2-meta-governance-exposure.md) | `R2 (2,1,0)` | `{S3, S4, S5}` | `{T2, T3, T4}` | `2` | Contiguous basal triad: biomedical cohorts and clinical archives lacking patient custody rights. |
| `M19` | [`S0R2` · Ch. 52](52-s0-r2-meta-governance-exposure.md) | `R2 (1,2,0)` | `{S1, S2, S3}` | `{T1, T4, T5}` | `2` | Contiguous basal triad: biophysics and Earth-system modeling without stewardship veto. |
| `M20` | [`S0R2` · Ch. 52](52-s0-r2-meta-governance-exposure.md) | `R2 (1,2,0)` | `{S1, S3, S4}` | `{T2, T4, T5}` | `3` | Planetary health and ecosystem toxicology lacking binding political leverage. |
| `M21` | [`S0R2` · Ch. 52](52-s0-r2-meta-governance-exposure.md) | `R2 (1,2,0)` | `{S1, S3, S5}` | `{T3, T4, T5}` | `4` | Paleoecology and deep-time stratigraphy disconnected from present policy custody. |
| `M22` | [`S0R3` · Ch. 53](53-s0-r3-meta-vital-exposure.md) | `R3 (2,0,1)` | `{S2, S4, S6}` | `{T1, T2, T6}` | `4` | Automated psychometric or clinical scoring paired with attention markets without somatic limits. |
| `M23` | [`S0R3` · Ch. 53](53-s0-r3-meta-vital-exposure.md) | `R3 (2,0,1)` | `{S2, S4, S7}` | `{T1, T2, T7}` | `5` | Actuarial risk scores and courtroom forensics divorced from embodied recovery times. |
| `M24` | [`S0R3` · Ch. 53](53-s0-r3-meta-vital-exposure.md) | `R3 (2,0,1)` | `{S2, S5, S6}` | `{T1, T3, T6}` | `4` | Platform and synthetic-text loops treating the digital archive as a closed world. |
| `M25` | [`S0R3` · Ch. 53](53-s0-r3-meta-vital-exposure.md) | `R3 (2,0,1)` | `{S2, S5, S7}` | `{T1, T3, T7}` | `5` | Cryptographic provenance guaranteeing document seals while blind to physical sensor failure. |
| `M26` | [`S0R3` · Ch. 53](53-s0-r3-meta-vital-exposure.md) | `R3 (2,0,1)` | `{S4, S5, S6}` | `{T2, T3, T6}` | `2` | Contiguous upper triad: media ecology, diagnostic labeling, and reputational pricing. |
| `M27` | [`S0R3` · Ch. 53](53-s0-r3-meta-vital-exposure.md) | `R3 (2,0,1)` | `{S4, S5, S7}` | `{T2, T3, T7}` | `3` | Transitional justice and testimonial archives under physical witness or record loss risk. |
| `M28` | [`S0R3` · Ch. 53](53-s0-r3-meta-vital-exposure.md) | `R3 (1,0,2)` | `{S2, S6, S7}` | `{T1, T6, T7}` | `5` | Financial engineering and smart contracts closing symbolic-legal loops without physical capacity. |
| `M29` | [`S0R3` · Ch. 53](53-s0-r3-meta-vital-exposure.md) | `R3 (1,0,2)` | `{S4, S6, S7}` | `{T2, T6, T7}` | `3` | Health insurance pricing and malpractice incentives divorced from biological healing rates. |
| `M30` | [`S0R3` · Ch. 53](53-s0-r3-meta-vital-exposure.md) | `R3 (1,0,2)` | `{S5, S6, S7}` | `{T3, T6, T7}` | `2` | Contiguous upper triad: accounting, IP registries, and title deeds detached from mass balance. |
| `M31` | [`S0R4` · Ch. 54](54-s0-r4-meta-epistemic-exposure.md) | `R4 (0,2,1)` | `{S1, S3, S6}` | `{T4, T5, T6}` | `5` | Resource extraction pushing physical and living limits directly under market pricing. |
| `M32` | [`S0R4` · Ch. 54](54-s0-r4-meta-epistemic-exposure.md) | `R4 (0,2,1)` | `{S1, S3, S7}` | `{T4, T5, T7}` | `6` | Unmediated end-to-end: sovereign decrees or emergency zoning without epistemic checks. |
| `M33` | [`S0R4` · Ch. 54](54-s0-r4-meta-epistemic-exposure.md) | `R4 (0,1,2)` | `{S1, S6, S7}` | `{T5, T6, T7}` | `6` | Unmediated end-to-end: leverage and limited liability colliding blindly with physical limits. |
| `M34` | [`S0R4` · Ch. 54](54-s0-r4-meta-epistemic-exposure.md) | `R4 (0,1,2)` | `{S3, S6, S7}` | `{T4, T6, T7}` | `4` | Life patenting, quotas, and commons enclosure without ecological monitoring or archives. |
| `M35` | [`S0R5` · Ch. 55](55-s0-r5-meta-pure-epistemic.md) | `R5 (3,0,0)` | `{S2, S4, S5}` | `{T1, T2, T3}` | `3` | Isolated pure-epistemic triad across formalism, clinical evaluation, and archive. |

Inside Strata I–VII, the combinatorial layer crosses the seven integrative strata $S\_1$–$S\_7$ (each fixed to one anchor guard site as a **designation recorded rather than derived**: $S\_1 \leftrightarrow T\_5$, $S\_2 \leftrightarrow T\_1$, $S\_3 \leftrightarrow T\_4$, $S\_4 \leftrightarrow T\_2$, $S\_5 \leftrightarrow T\_3$, $S\_6 \leftrightarrow T\_6$, and $S\_7 \leftrightarrow T\_7$) with the $\binom{7}{3} = 35$ guard triples, forming the orthogonal product $\mathcal{M} = \mathcal{S} \times \binom{\mathcal{T}}{3}$ of size $7 \times 35 = 245$. Canonical projection $\pi : (S\_i, g) \mapsto \bigl(S\_i, \mathrm{Regime}\_{\mathrm{Vandermonde}}(g)\bigr)$ maps each stratum onto the five mutually exclusive Vandermonde exposure regimes (`R1`–`R5`, with fiber counts `12 + 9 + 9 + 4 + 1 = 35`), giving $7 \times 5 = 35$ quotient chapters `S1R1`–`S7R5` across Chapters `56`–`90`. Within each stratum $S\_i$, the $35$ triples split relative to $T^\ast(S\_i)$ into $15$ endogenous ($T^\ast(S\_i) \in g$) and $20$ exogenous ($T^\ast(S\_i) \notin g$) configurations, yielding $105 + 140 = 245$ across all seven strata.

Two coupled graph layers organize those quotients and configurations: $\mathcal{G}\_1$ is the $35$-node acyclic dependency DAG printed by each chapter's ancestor blockquote (`83` directed edges, rooted uniquely at `S1R1` with $\text{in-degree} = 0$ and ending in eight terminal sinks `S1R3`, `S3R3`, `S4R4`, `S4R5`, `S5R4`, `S7R2`, `S7R4`, `S7R5`, with $|\mathrm{Cone}(S\_7 R\_1)| = 12$ and $|\mathrm{Cone}(S\_7 R\_5)| = 24$), partitioning the $245$ configurations of the product ladder $P\_7 \square J(7, 3)$ ($1{,}680$ edges) and full product $K\_7 \square J(7, 3)$ ($18$-regular, $2{,}205$ edges) into quotient fibers as a set-level dependency and inheritance relation (encoding inter-chapter dependency cones $\mathrm{Cone}(Q\_i)$ and the monotone cone fold $\mathcal{H}(Q\_i) = \min\_{Q\_j \in \mathrm{Cone}(Q\_i)} M\_{\mathrm{Leontief}}(Q\_j)$ of [Appendix A.6](appendix-a-mathematics.md), rather than an adjacency-preserving graph homomorphism from $P\_7 \square J(7, 3)$, since Johnson-adjacent triples across distinct regimes need not be adjacent in $\mathcal{G}\_1$ and DAG edges such as `S7R1` to `S7R5` express dependency inheritance rather than Johnson adjacency); and $\mathcal{G}\_2 = J(7, 3)$ is the horizontal Johnson graph inside every stratum (all $\binom{7}{3} = 35$ guard triples connected whenever two triples share exactly two active guards), regular of degree $3(7 - 3) = 12$ ($210$ edges), whose induced subgraphs ($K\_3 \square K\_2 \square K\_2$ for `R1`, $J(5, 3) \setminus \lbrace \lbrace T\_1, T\_2, T\_3\rbrace\rbrace$ literally for `R2` and isomorphically for `R3` under $\lbrace T\_4, T\_5\rbrace \leftrightarrow \lbrace T\_6, T\_7\rbrace$, $K\_4$ for `R4`, and $K\_1$ for `R5`) structure each chapter's sections.

Unlike Stage two's per-axis trajectory requirement, a `0` entry in Table B.1's $(E, V, G)$ signatures records only a zero local guard count ($k\_a = 0$ in a triple of that regime fiber, inherited upstream across its parents in $\mathcal{G}\_1$ via $\mathrm{Cone}(Q\_i)$), never setting normalized trajectory axis score $S\_a = 0$ and never triggering Stage-2 `Unparsable` syntactic rejection. Table B.1 maps the thirty-five quotients, Table B.2 enumerates the thirty-five Vandermonde triples per stratum, and Table B.3 indexes all $245$ stratum–triple configurations as a non-verdict navigation registry subordinate to Chapters `56`–`90`.

### Table B.1 — Complete 35-Quotient Multilayer Knowledge Graph Mapping (Part V)

| Quotient | Ch | Stratum | Anchor | Regime | Signatures (E,V,G) | Fiber (Endo/Exo) | Absorbs Legacy | Chapter Focus & Canonical Isomorphism |
| :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :--- |
| `S1R1` | 56 | `S1` | `T5` | Trans-Triadic Keystone | `(1,1,1)` | `12 (6/6)` | `L01, L05` | Two-tape separation (`télos`/`skopós`), $\mathrm{TTS}\_{\mathrm{survival}} > \mathrm{TTR}\_{\mathrm{eff}}$, Griffith crack $a\_c$, and Weibull weakest link $\min\_i R\_i$ |
| `S1R2` | 57 | `S1` | `T5` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (6/3)` | `L04` | Lorenz Lyapunov horizon $\tau\_{\mathrm{Lyap}}$, subgrid closure, 4D-Var/CRPS assimilation, and ungoverned forecast thresholds |
| `S1R3` | 58 | `S1` | `T5` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (0/9)` | `—` | Target-driven engineering, materials certification, patent races, and safety compliance without physical survival slack |
| `S1R4` | 59 | `S1` | `T5` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (3/1)` | `L02, L03` | Kingman heavy-traffic hyperbola, Motter–Lai cascade tolerance $\alpha\_{\mathrm{tol}}$, Wirtinger–RCC ceiling, and Anderson–Morley 1-hop budget |
| `S1R5` | 60 | `S1` | `T5` | Pure Epistemic Concentration | `(3,0,0)` | `1 (0/1)` | `—` | Pure experimental physics and system identification (`{T1, T2, T3}`) isolated from physical irreversibility and stewardship |
| `S2R1` | 61 | `S2` | `T1` | Trans-Triadic Keystone | `(1,1,1)` | `12 (4/8)` | `L08` | BIPM GUM Type A vs. Type B uncertainty, Bregman Pythagorean inequality, and CORP–PAV Moreau/cone calibration |
| `S2R2` | 62 | `S2` | `T1` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (5/4)` | `L06, L07` | Rice undecidability, Girard linear/affine resource types, Walley credal bounds, Manski missingness, and Stevens/Goff scale invariance |
| `S2R3` | 63 | `S2` | `T1` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (5/4)` | `L10` | Kerckhoffs–Shannon secrecy, Dolev–Yao adversary, ZK soundness *e*-values, `FROST` atomic nonces, and silicon side channels |
| `S2R4` | 64 | `S2` | `T1` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (0/4)` | `—` | Real-time control loops, deterministic automation, and operational protocols without empirical framing or archival self-audit |
| `S2R5` | 65 | `S2` | `T1` | Pure Epistemic Concentration | `(3,0,0)` | `1 (1/0)` | `L09` | Fisher randomization, additive Kish–Moulton $\mathrm{DEFF}\_{\mathrm{total}}$, hierarchical $\mathrm{DER}\_k$, Meng's $\rho\_{R,Y}$, and *e*-BH multiverse screening |
| `S3R1` | 66 | `S3` | `T4` | Trans-Triadic Keystone | `(1,1,1)` | `12 (6/6)` | `L11, L12, L13` | Hopfield–Ninio–McKeithan kinetic proofreading, Waddington *chreod*/Kramers escape, and two-signal conjunctive immune gate + `S3*` |
| `S3R2` | 67 | `S3` | `T4` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (6/3)` | `L14, L15` | Hennig cladistics, Bowker–Star residual bins, Alroy synonym flux, `BFO` continuants/transitive relations, and Signor–Lipps / Strauss–Sadler range extension |
| `S3R3` | 68 | `S3` | `T4` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (0/9)` | `—` | Biodiversity governance, CITES/Red List regulatory lag, genetic patents, and bureaucratic biosafety below biological doubling times |
| `S3R4` | 69 | `S3` | `T4` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (3/1)` | `—` | Agroecology, industrial fisheries yields, forestry, and operational bioengineering under unmeasured ecological selection |
| `S3R5` | 70 | `S3` | `T4` | Pure Epistemic Concentration | `(3,0,0)` | `1 (0/1)` | `—` | Statistical genomics, GWAS winner's curse, reference-ancestry bias, and *in vitro* biological inference without somatic or stewardship guards |
| `S4R1` | 71 | `S4` | `T2` | Trans-Triadic Keystone | `(1,1,1)` | `12 (4/8)` | `L20` | Tragic *hamartía*/*anagnórisis*, Chevallard–Messick anti-Goodhart audit, Vygotsky ZPD, and applied aesthetic/acoustic judgment |
| `S4R2` | 72 | `S4` | `T2` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (5/4)` | `L16, L17` | Pauker–Kassirer vs. split-ledger cutoff $p^\ast\_{\mathrm{inst}}$, therapeutic index tail ratios, Kermack–McKendrick $R\_t$, and `Chao2` ascertainment |
| `S4R3` | 73 | `S4` | `T2` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (5/4)` | `L18, L19` | Hill (1965) nine causal viewpoints, spontaneous-reporting $\rho\_{R,Y}$, Ioannidis $\mathrm{PPV}$, Smaldino–McElreath selection, and *e*-BH FDR control |
| `S4R4` | 74 | `S4` | `T2` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (0/4)` | `—` | Hospital triage, emergency clinical protocols, and ICU bed-capacity operations running under unmeasured archival exclusions |
| `S4R5` | 75 | `S4` | `T2` | Pure Epistemic Concentration | `(3,0,0)` | `1 (1/0)` | `—` | Randomized clinical trials, pure psychometrics, and diagnostic test severity isolated from care exhaustion and liability |
| `S5R1` | 76 | `S5` | `T3` | Trans-Triadic Keystone | `(1,1,1)` | `12 (4/8)` | `L23` | Efremov taphonomic filter $P(S \mid A)$, window decay $S(T) = e^{-\lambda T}$, survival reweighting, and inclusion-rule seals |
| `S5R2` | 77 | `S5` | `T3` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (5/4)` | `L22` | Lachmann *stemma codicum*, fixed-point $(\tau, \sigma)$ error severity, and Leiden epigraphic `[...]` combinatorics $A^k$ |
| `S5R3` | 78 | `S5` | `T3` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (5/4)` | `L21, L24, L25` | Grammatical evidentials, Fricker testimonial justice, Trouillot/Stoler archival grain, and Innis/recommender performative amplification |
| `S5R4` | 79 | `S5` | `T3` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (0/4)` | `—` | Information-flow infrastructures, visual-architectural design (Tufte, Norman), and automated moderation under blind archives |
| `S5R5` | 80 | `S5` | `T3` | Pure Epistemic Concentration | `(3,0,0)` | `1 (1/0)` | `—` | Bibliometrics, corpus linguistics, and forensic archival science (`{T1, T2, T3}`) decoupled from physical capacity and institutional governance |
| `S6R1` | 81 | `S6` | `T6` | Trans-Triadic Keystone | `(1,1,1)` | `12 (6/6)` | `L28, L29` | Cramér–Lundberg ruin, coherent Expected Shortfall, endogenous leverage cycles, Pacioli double-entry conservation, and Sen poverty axioms |
| `S6R2` | 82 | `S6` | `T6` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (0/9)` | `L26` | Wald SPRT boundaries, Gittins bandit index, and Dixit–Pindyck irreversible option value without performative or liability guards |
| `S6R3` | 83 | `S6` | `T6` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (6/3)` | `L27, L30` | Perdomo performative stability, minimax adversarial classification, Holmström–Milgrom multitask distortion, Hurwicz incentives, and Innes liability |
| `S6R4` | 84 | `S6` | `T6` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (3/1)` | `—` | Just-in-time supply chains, lean logistics, and high-frequency execution governed by tight schedules and contracts without archival error bounds |
| `S6R5` | 85 | `S6` | `T6` | Pure Epistemic Concentration | `(3,0,0)` | `1 (0/1)` | `—` | Causal econometrics, structural identification, and pure official statistics (`{T1, T2, T3}`) stripped of solvency and governance buffers |
| `S7R1` | 86 | `S7` | `T7` | Trans-Triadic Keystone | `(1,1,1)` | `12 (6/6)` | `L32, L35` | Learned Hand $B < P \cdot L$ with tail amplification, constitutional supermajority status-quo lock, Ostrom 8 principles, and planetary boundaries |
| `S7R2` | 87 | `S7` | `T7` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (0/9)` | `—` | Environmental risk modeling, flood hydrology, and unmandated land-use planning lacking statutory veto and spillover liability |
| `S7R3` | 88 | `S7` | `T7` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (6/3)` | `L31` | Blackstone asymmetric error loss, likelihood-ratio forensic weight, and chain-of-custody seals under saturated defender queues |
| `S7R4` | 89 | `S7` | `T7` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (3/1)` | `L33, L34` | FLP impossibility, Castro–Liskov $3f+1$, 1-hop Byzantine CRDT rehabilitation, Perrow tight coupling, Rasmussen drift, and hardwired SCRAM |
| `S7R5` | 90 | `S7` | `T7` | Pure Epistemic Concentration | `(3,0,0)` | `1 (0/1)` | `—` | Jurimetrics, evidentiary auditing, and pure regulatory evaluation (`{T1, T2, T3}`) separated from enforcement latency and accountability |

### Table B.2 — Canonical 35-Triple Vandermonde Fiber per Stratum

| Regime | Fine Signature | Triple Set (Exhausting $\binom{7}{3} = 35$ in Each Stratum) | Count |
| :--- | :---: | :--- | :---: |
| `R1` Trans-Triadic Keystone | `(1, 1, 1)` | `{T1,T4,T6}`, `{T1,T4,T7}`, `{T1,T5,T6}`, `{T1,T5,T7}`, `{T2,T4,T6}`, `{T2,T4,T7}`, `{T2,T5,T6}`, `{T2,T5,T7}`, `{T3,T4,T6}`, `{T3,T4,T7}`, `{T3,T5,T6}`, `{T3,T5,T7}` | `12` |
| `R2` Governance Axial Exposure | `(2, 1, 0)` | `{T1,T2,T4}`, `{T1,T2,T5}`, `{T1,T3,T4}`, `{T1,T3,T5}`, `{T2,T3,T4}`, `{T2,T3,T5}` | `6` |
| `R2` Governance Axial Exposure | `(1, 2, 0)` | `{T1,T4,T5}`, `{T2,T4,T5}`, `{T3,T4,T5}` | `3` |
| `R3` Vital Axial Exposure | `(2, 0, 1)` | `{T1,T2,T6}`, `{T1,T2,T7}`, `{T1,T3,T6}`, `{T1,T3,T7}`, `{T2,T3,T6}`, `{T2,T3,T7}` | `6` |
| `R3` Vital Axial Exposure | `(1, 0, 2)` | `{T1,T6,T7}`, `{T2,T6,T7}`, `{T3,T6,T7}` | `3` |
| `R4` Epistemic Axial Exposure | `(0, 2, 1)` | `{T4,T5,T6}`, `{T4,T5,T7}` | `2` |
| `R4` Epistemic Axial Exposure | `(0, 1, 2)` | `{T4,T6,T7}`, `{T5,T6,T7}` | `2` |
| `R5` Pure Epistemic Concentration | `(3, 0, 0)` | `{T1,T2,T3}` | `1` |

### Table B.3 — Complete 245-Configuration Registry Across Strata I–VII

The signature $(k\_1, k\_2, k\_3) := (E, V, G)$ counts only the **local** guard sites inside each triple ($k\_a = 0$ marks local axial exposure supplied upstream via $\mathrm{Cone}(Q\_i)$ in $\mathcal{G}\_1$, never setting $S\_a = 0$ or triggering Stage-2 `Unparsable`). Stratum anchors (`S1` $\leftrightarrow$ `T5*`, `S2` $\leftrightarrow$ `T1*`, `S3` $\leftrightarrow$ `T4*`, `S4` $\leftrightarrow$ `T2*`, `S5` $\leftrightarrow$ `T3*`, `S6` $\leftrightarrow$ `T6*`, `S7` $\leftrightarrow$ `T7*`) are **designations recorded rather than derived**; `Endo` marks triples containing $T^\ast(S\_i)$, `Exo` omits it, and `L01`–`L35` records absorbed legacy units. This table is a non-verdict navigation registry subordinate strictly to Chapters `56`–`90`.

#### Stratum I — Basal Physical-Dynamical, Thermodynamic, and Spatiotemporal Regimes (`S1` · Anchor `T5*` · `001`–`035`)

| # | Quotient / Ch. | Regime | Triple | Type / Legacy | Domain Role & Mechanism |
| :---: | :--- | :---: | :--- | :---: | :--- |
| 001 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T6}` | Exo | State-partition framing and strain tolerances paired with throughput targets. |
| 002 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T7}` | Exo | Geometric tolerance definitions bound directly to pre-run structural liability. |
| 003 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T6}` | Endo | Human-in-the-loop pacing and reaction clocks guarded against Goodharted reaction-time KPIs. |
| 004 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T7}` | Endo · `L01` | Micro-kinetic control: race between physical collision clock ($\mathrm{TTS}\_{\mathrm{survival}}$), friction circle, and takeover latency under accountability (*télos* vs. *skopós*). |
| 005 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T6}` | Exo | Crack-tail severity testing paired with Goodhart-resistant non-destructive tolerances. |
| 006 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T7}` | Exo · `L05` | Continuum fracture mechanics (Griffith, Weibull weakest link, snap-through folds) coupled to legal liability for sub-resolution flaws and punitive-damages precedent (*Grimshaw v. Ford*). |
| 007 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T6}` | Endo | Severe fatigue detection and crack-propagation testing in irreversible time under operational availability pressure. |
| 008 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T7}` | Endo | Time-to-cleavage and undrained static liquefaction clocks bound to strict operator liability. |
| 009 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T6}` | Exo | Non-destructive material-defect inspection registries under utilization scorecards hiding sub-resolution flaws. |
| 010 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T7}` | Exo | Bitemporal load receipts and structural reviews blocking frontline scapegoating. |
| 011 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T6}` | Endo | Real-time *télos*/*skopós* sensor telemetry tracking takeover clocks under SLA metrics (DMV vs. CHP). |
| 012 | [`S1R1` · Ch. 56](56-s1-r1-physical-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T7}` | Endo | Flight and actuation black boxes pairing pre-sealed survival limits with strict liability. |
| 013 | [`S1R2` · Ch. 57](57-s1-r2-physical-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T4}` | Exo | Turbulence subgrid closures exposed to uncalibrated framing and severity drift without governance ($k\_3 = 0$). |
| 014 | [`S1R2` · Ch. 57](57-s1-r2-physical-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T5}` | Endo | Analysis gain and error testing across chaotic predictability horizons without institutional restraint. |
| 015 | [`S1R2` · Ch. 57](57-s1-r2-physical-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T4}` | Exo | Paleoclimate proxy calibrations exposed to unlogged record exclusions without institutional governance ($k\_3 = 0$). |
| 016 | [`S1R2` · Ch. 57](57-s1-r2-physical-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T5}` | Endo | Geophysical fluid dynamics: state framing, observation archives, and Lyapunov horizons in deterministic chaos (Lorenz-63; assimilation on Lorenz-96). |
| 017 | [`S1R2` · Ch. 57](57-s1-r2-physical-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T4}` | Exo | Laboratory boundary-layer setups exposed to nonlinear scale extrapolation without institutional governance ($k\_3 = 0$). |
| 018 | [`S1R2` · Ch. 57](57-s1-r2-physical-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T5}` | Endo | Data assimilation (EnKF/4D-Var) testing chaotic trajectory divergence in temporal archives without external veto. |
| 019 | [`S1R2` · Ch. 57](57-s1-r2-physical-governance-exposure.md) | `R2 (1,2,0)` | `{T1, T4, T5}` | Endo | Subgrid parameterizations and vital closure of flow models (scale plus Lyapunov time) exposed to capture without governance ($k\_3 = 0$). |
| 020 | [`S1R2` · Ch. 57](57-s1-r2-physical-governance-exposure.md) | `R2 (1,2,0)` | `{T2, T4, T5}` | Endo | Tail-gust severity (Jensen convex shortfall $\Delta\_J > 0$, cubic wind-power flux $W^3$, and lower warning horizon $\tau\_q$) without governance ($k\_3 = 0$). |
| 021 | [`S1R2` · Ch. 57](57-s1-r2-physical-governance-exposure.md) | `R2 (1,2,0)` | `{T3, T4, T5}` | Endo · `L04` | Reanalysis and sequential assimilation over geophysical archives exposed to representation error and capture without `T6`/`T7`. |
| 022 | [`S1R3` · Ch. 58](58-s1-r3-physical-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T6}` | Exo | Certification dossiers and test coupons under schedule targets ignoring thermal transients (*Challenger*). |
| 023 | [`S1R3` · Ch. 58](58-s1-r3-physical-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T7}` | Exo | Code formulas applied to altered geometries under liability statutes without physical load recalculation. |
| 024 | [`S1R3` · Ch. 58](58-s1-r3-physical-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T6}` | Exo | Deformation and creep tracking under static categories and operational targets without a collapse clock (*Vajont*). |
| 025 | [`S1R3` · Ch. 58](58-s1-r3-physical-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T7}` | Exo | Stamped working-drawing revisions breaking the load path without *as-built* physical verification (*Hyatt Regency*). |
| 026 | [`S1R3` · Ch. 58](58-s1-r3-physical-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T6}` | Exo | Normalization of deviance (Vaughan) and incubation lag (Turner): recurring anomalies archived and reclassified as acceptable risk (*Challenger*). |
| 027 | [`S1R3` · Ch. 58](58-s1-r3-physical-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T7}` | Exo | Defensive litigation archives certifying bench compliance while actual field loads double. |
| 028 | [`S1R3` · Ch. 58](58-s1-r3-physical-vital-exposure.md) | `R3 (1,0,2)` | `{T1, T6, T7}` | Exo | Legacy visual inspections and compliance contracts blind to undersized structural gusset plates (*I-35W bridge*). |
| 029 | [`S1R3` · Ch. 58](58-s1-r3-physical-vital-exposure.md) | `R3 (1,0,2)` | `{T2, T6, T7}` | Exo | Personal-safety metrics (`TRIR`) masking missing process containment and flare margins (*BP Texas City*). |
| 030 | [`S1R3` · Ch. 58](58-s1-r3-physical-vital-exposure.md) | `R3 (1,0,2)` | `{T3, T6, T7}` | Exo | Formal permit-to-work paperwork without physical energy isolation across shift handover (*Piper Alpha*). |
| 031 | [`S1R4` · Ch. 59](59-s1-r4-physical-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T6}` | Endo · `L03` | Coupled physical networks (power grids, Motter–Lai cascade tolerance) under operational targets without epistemic framing. |
| 032 | [`S1R4` · Ch. 59](59-s1-r4-physical-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T7}` | Endo | Delay ceilings, physical islanding, and liability in coupled meshes without epistemic audit of hidden states. |
| 033 | [`S1R4` · Ch. 59](59-s1-r4-physical-epistemic-exposure.md) | `R4 (0,1,2)` | `{T4, T6, T7}` | Exo · `L02` | Meso-buffered queues (Kingman), retry storms, and storage buildup under SLAs and truncated liability. |
| 034 | [`S1R4` · Ch. 59](59-s1-r4-physical-epistemic-exposure.md) | `R4 (0,1,2)` | `{T5, T6, T7}` | Endo | Deadlines and contracts lacking nonlinear queue/graph scaling (`T4`), blind to censored balking ($\rho\_{R,Y} \ne 0$), clustering ($\mathrm{DEFF}$), and partial identification ($k\_1 = 0$). |
| 035 | [`S1R5` · Ch. 60](60-s1-r5-physical-pure-epistemic.md) | `R5 (3,0,0)` | `{T1, T2, T3}` | Exo | Experimental physics and pure system identification (nonlinear excitation, IPK drift, $G$/OPERA timing, TOMS QC flags, dynamometer vs. road gap) without vital buffers or governance. |

#### Stratum II — Formal, Computable, Cryptographic, Metrological, and Methodological Foundations (`S2` · Anchor `T1*` · `036`–`070`)

| # | Quotient / Ch. | Regime | Triple | Type / Legacy | Domain Role & Mechanism |
| :---: | :--- | :---: | :--- | :---: | :--- |
| 036 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T6}` | Endo | Measurand definition locked to invariant Fisher–Rao/Bregman geometry against performative loss choice. |
| 037 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T7}` | Endo | Monte Carlo distribution propagation (JCGM 101/102) and measurand-dependent coverage regions (ellipsoidal vs. smallest high-density) under uncapped external liability. |
| 038 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T6}` | Endo | Calibration framing-validity cutoffs under instrument drift guarded against strategic deferral of recalibration. |
| 039 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T7}` | Endo | Mandatory expired-frame shutdown duties (`T1*`) bound to non-revocable legal custody. |
| 040 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T6}` | Exo | Post-data discrepancy checks and Welch–Satterthwaite truncation ($\nu\_{\mathrm{eff}}$) tied to proper-score gaming guards. |
| 041 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T7}` | Exo | Multivariate LPU-vs-Monte Carlo validation residuals coupled to external injury standing under metrological liability. |
| 042 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T6}` | Exo | Instrument drift rates ($\dot{u}\_B > 0$) eroding test severity before strategic audit gaming masks the loss. |
| 043 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T7}` | Exo | Finite recalibration lead times paired with mandatory physical witness triggers when drift thresholds break. |
| 044 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T6}` | Exo · `L08` | GUM Type A/Type B quadrature chain, Bregman/CORP–PAV projection, and circular calibration closure $\mathcal{F}\_{\mathrm{cal}}$ under targets. |
| 045 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T7}` | Exo | Immutable bitemporal custody of transfer chains (uncertainty monotonicity) and Cox KCRV degrees of equivalence in key comparisons (CIPM MRA) under legal accountability. |
| 046 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T6}` | Exo | Certificate expiry intervals policed against performative re-dating, silent firmware edits, and *certificate shopping* driven by low declared $u\_B$. |
| 047 | [`S2R1` · Ch. 61](61-s2-r1-formal-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T7}` | Exo | Raw-reading archive retention and technician veto rights bound to recalibration deadlines under legal accountability. |
| 048 | [`S2R2` · Ch. 62](62-s2-r2-formal-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T4}` | Endo · `L07` | Empty-cell ontology (Agniel et al.), Walley credal bounds, Stevens scales, ordinal non-identification (Goff), and sparse DIF (Wallin–Huang) without governance. |
| 049 | [`S2R2` · Ch. 62](62-s2-r2-formal-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T5}` | Endo | Sequential testing clocks (O'Brien–Fleming / Lan–DeMets $\alpha$-spending; anytime-valid `mSPRT`) lacking clock-reset locks. |
| 050 | [`S2R2` · Ch. 62](62-s2-r2-formal-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T4}` | Endo | Evolving database schema versioning (Roddick; 171 MediaWiki schema versions, Curino et al.) without governance over silent edits. |
| 051 | [`S2R2` · Ch. 62](62-s2-r2-formal-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T5}` | Endo | Bitemporal retention (`SQL:2011`, Snodgrass) separating event time and availability, yet lacking accountability over write privilege. |
| 052 | [`S2R2` · Ch. 62](62-s2-r2-formal-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T4}` | Exo | Scale-locked severity archives and GUM budgets delegating upstream `T1` framing without local control. |
| 053 | [`S2R2` · Ch. 62](62-s2-r2-formal-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T5}` | Exo | Windowed real-time audits (confidence sequences plus bitemporal cuts) exposed to upstream denominator manipulation. |
| 054 | [`S2R2` · Ch. 62](62-s2-r2-formal-governance-exposure.md) | `R2 (1,2,0)` | `{T1, T4, T5}` | Endo · `L06` | Computable $\mathrm{LL}(1)$ syntax (Rice/Turing), linear/affine types (Girard, $\lambda\_{\mathrm{Rust}}$), `unsafe`/`FFI` seams, expiry windows $[a\_i, b\_i]$, and Ariane 5/MCO. |
| 055 | [`S2R2` · Ch. 62](62-s2-r2-formal-governance-exposure.md) | `R2 (1,2,0)` | `{T2, T4, T5}` | Exo | Real-time severity under fixed types (Liu–Layland RMS utilization bound $U\_{\mathrm{RM}}$) without governance over disabled interlocks. |
| 056 | [`S2R2` · Ch. 62](62-s2-r2-formal-governance-exposure.md) | `R2 (1,2,0)` | `{T3, T4, T5}` | Exo | Post-seal cryptographic provenance (Haber–Stornetta timestamps, Crosby–Wallach Merkle trees) vulnerable to split-view equivocation without external `T6` witness or `T7` liability ($k\_3 = 0$). |
| 057 | [`S2R3` · Ch. 63](63-s2-r3-formal-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T6}` | Endo | Adversary modeling and zero-knowledge proofs (`ZKP`) under strategic incentives without physical side-channel protection. |
| 058 | [`S2R3` · Ch. 63](63-s2-r3-formal-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T7}` | Endo | Cryptographic specifications and soundness *e*-processes under contractual liability without a physical timing budget. |
| 059 | [`S2R3` · Ch. 63](63-s2-r3-formal-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T6}` | Endo | Sealed transcripts and cryptographic commitments tying pre-seal custody (`T3`) to secrecy under adaptive adversary (`T6`), exposed to timing side channels and silicon faults ($k\_2 = 0$). |
| 060 | [`S2R3` · Ch. 63](63-s2-r3-formal-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T7}` | Endo | Pre-seal key custody and commitment logs under legal liability lacking defense against timing side channels and silicon degradation/RowHammer ($k\_2 = 0$). |
| 061 | [`S2R3` · Ch. 63](63-s2-r3-formal-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T6}` | Exo | Probabilistic proof auditing (*e*-processes, Fiat–Shamir) tied to pre-seal custody (`T3`) against adaptive adversary (`T6`), exposed to verifier queue saturation and timing/silicon channels ($k\_2 = 0$). |
| 062 | [`S2R3` · Ch. 63](63-s2-r3-formal-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T7}` | Exo | Archived soundness proofs under pre-seal custody with rotation and redress duties under `T7`, blind to verifier queue saturation and silicon degradation ($k\_2 = 0$). |
| 063 | [`S2R3` · Ch. 63](63-s2-r3-formal-vital-exposure.md) | `R3 (1,0,2)` | `{T1, T6, T7}` | Endo | Protocol contracts and cryptographic governance quorums lacking electrical/timing silicon budgets (timing channels, RowHammer; $k\_2 = 0$). |
| 064 | [`S2R3` · Ch. 63](63-s2-r3-formal-vital-exposure.md) | `R3 (1,0,2)` | `{T2, T6, T7}` | Exo · `L10` | Cryptographic protocols, threshold nonces, and adversarial verification (perfect secrecy and probabilistic soundness defeated by timing and silicon leakage). |
| 065 | [`S2R3` · Ch. 63](63-s2-r3-formal-vital-exposure.md) | `R3 (1,0,2)` | `{T3, T6, T7}` | Exo | Post-seal digests/MACs under full governance certifying records after $t\_{\mathrm{disp}}$ without preventing vital collapse or pre-seal exclusion. |
| 066 | [`S2R4` · Ch. 64](64-s2-r4-formal-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T6}` | Exo | `CBF-QP` safety filters (Ames et al.) and hard deadlines optimizing targets without epistemic model audit or accountability. |
| 067 | [`S2R4` · Ch. 64](64-s2-r4-formal-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T7}` | Exo | Ironies of automation (Bainbridge), mode error (Sarter–Woods), and skill atrophy leaving operators liable for abnormal transitions. |
| 068 | [`S2R4` · Ch. 64](64-s2-r4-formal-epistemic-exposure.md) | `R4 (0,1,2)` | `{T4, T6, T7}` | Exo | Supervisory DES control (Ramadge–Wonham / Lin–Wonham) and model checking (Alpern–Schneider, Baier–Katoen) blind to deadline races and unmodeled states. |
| 069 | [`S2R4` · Ch. 64](64-s2-r4-formal-epistemic-exposure.md) | `R4 (0,1,2)` | `{T5, T6, T7}` | Exo | Rigid SLAs, trust calibration (Lee–See), boundary drift (Rasmussen), and moral crumple zones (Elish) blind to physical saturation. |
| 070 | [`S2R5` · Ch. 65](65-s2-r5-formal-pure-epistemic.md) | `R5 (3,0,0)` | `{T1, T2, T3}` | Endo · `L09` | Experimental design, complex sampling, the fundamental problem of causal inference, and privacy–utility bounds in pure isolation ($k\_2 = k\_3 = 0$). |

#### Stratum III — Molecular, Evolutionary, Immunological, and Deep-Time Living Systems (`S3` · Anchor `T4*` · `071`–`105`)

| # | Quotient / Ch. | Regime | Triple | Type / Legacy | Domain Role & Mechanism |
| :---: | :--- | :---: | :--- | :---: | :--- |
| 071 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T6}` | Endo | Metabolic strain engineering under scale-dependent selection versus reification into single-condition yield targets. |
| 072 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T7}` | Endo | Synthetic containment bound to formal type/scale boundaries and liability for out-of-range escape. |
| 073 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T6}` | Exo · `L12` | Morphogenesis: morphogen gradients, nonlinear clearance, bistable locks, and Kramers escape under fixed-slide bias. |
| 074 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T7}` | Exo | Irreversible developmental thresholds or ecological transitions requiring halt before the competence window closes. |
| 075 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T6}` | Endo | Scale-aware honest signaling under mimicry across body sizes (cost breakdown via ratio gaming). |
| 076 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T7}` | Endo | Heavy-tailed ecotoxicological testing under legal liability against truncated acute assays omitting bioaccumulation. |
| 077 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T6}` | Exo · `L11` | Biochemical kinetics: Briggs–Haldane QSSA, kinetic proofreading, and futile cycling under Lineweaver–Burk distortion. |
| 078 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T7}` | Exo · `L13` | Immune self-governance: two-signal gate, AIRE/mTEC purge, and Treg brake against autoimmunity, strained by institutional split ledgers. |
| 079 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T6}` | Endo | Long-term ecological monitoring and trait-scale registries at risk of collapsing into a checklist (Brake 4). |
| 080 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T7}` | Endo | Community-stewarded biobanks with untruncated inclusion and consent protecting $\Theta\_{\mathrm{basin}}$. |
| 081 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T6}` | Exo | Dynamic phenotypic surveillance tracking recovery clocks against archival delays inside doubling windows. |
| 082 | [`S3R1` · Ch. 66](66-s3-r1-living-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T7}` | Exo | Pre-registered bitemporal biosurveillance chains with baseline $m(0)$ blocking hidden allostatic wear down to $m = 0$. |
| 083 | [`S3R2` · Ch. 67](67-s3-r2-living-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T4}` | Endo | Character coding and congruence testing under evolutionary allometry, vulnerable to capture without governance. |
| 084 | [`S3R2` · Ch. 67](67-s3-r2-living-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T5}` | Exo | Rate shifts in molecular clocks under statistical calibration lacking independent audit of anchor dates. |
| 085 | [`S3R2` · Ch. 67](67-s3-r2-living-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T4}` | Endo · `L14` | Taxonomy, systematics (Hennig synapomorphies, Alroy synonym flux), and formal ontologies (`BFO`) lacking veto against commercial capture. |
| 086 | [`S3R2` · Ch. 67](67-s3-r2-living-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T5}` | Exo · `L15` | Stratigraphy, paleobiology, and deep-time dating (Strauss–Sadler range extensions, U–Pb) without perimeter governance. |
| 087 | [`S3R2` · Ch. 67](67-s3-r2-living-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T4}` | Endo | Museum specimen series audited for measurement/scale bias without governance over collection bias. |
| 088 | [`S3R2` · Ch. 67](67-s3-r2-living-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T5}` | Exo | Fossil and physiological preservation gaps in comparative evolutionary-rate analyses without institutional brakes. |
| 089 | [`S3R2` · Ch. 67](67-s3-r2-living-governance-exposure.md) | `R2 (1,2,0)` | `{T1, T4, T5}` | Endo | Misframing of carrying capacity $K\_{\mathrm{cap}}$ and Allee thresholds in harvesting without open-access restraint. |
| 090 | [`S3R2` · Ch. 67](67-s3-r2-living-governance-exposure.md) | `R2 (1,2,0)` | `{T2, T4, T5}` | Endo | Absent severity tests on Tilman biodiversity portfolio effects against nonlinear regime shifts and open-access overexploitation (Gordon) without governance ($k\_3 = 0$). |
| 091 | [`S3R2` · Ch. 67](67-s3-r2-living-governance-exposure.md) | `R2 (1,2,0)` | `{T3, T4, T5}` | Endo | Multi-year catch logs with omitted discards and hyperstable `CPUE` lacking quota governance. |
| 092 | [`S3R3` · Ch. 68](68-s3-r3-living-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T6}` | Exo | Static listing thresholds and narrow ranges manipulated to sustain export quotas under anthropogenic Allee effects. |
| 093 | [`S3R3` · Ch. 68](68-s3-r3-living-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T7}` | Exo | Fragmentation tests and liability contracts omitting extinction debt (Tilman et al.) and hysteresis (Scheffer). |
| 094 | [`S3R3` · Ch. 68](68-s3-r3-living-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T6}` | Exo | Fungible ecological offsets trading old-growth forest for newly planted monocultures across century-scale lag $\Delta\tau\_{\mathrm{offset}}$ (Maron et al.). |
| 095 | [`S3R3` · Ch. 68](68-s3-r3-living-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T7}` | Exo | Contractual *no net loss* ledgers trading hollow-bearing mature trees for seedlings over a 146-year trajectory (Gibbons et al.) with no documented forest success (zu Ermgassen et al.). |
| 096 | [`S3R3` · Ch. 68](68-s3-r3-living-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T6}` | Exo | Extinction tests and CITES logs distorted by diplomatic lag (waits up to 19 years for listed taxa; up to 24 years still waiting, Frank & Wilcove) outrunning $\mathrm{TTS}\_{\mathrm{species}}^{\mathrm{exp}}$. |
| 097 | [`S3R3` · Ch. 68](68-s3-r3-living-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T7}` | Exo | Genetic patents (*neem* case) and Nagoya benefit-sharing bypassed via digital sequence information (`DSI`, Scholz et al.). |
| 098 | [`S3R3` · Ch. 68](68-s3-r3-living-vital-exposure.md) | `R3 (1,0,2)` | `{T1, T6, T7}` | Exo | Narrow framing of GMO and gene-drive constructs (Snow, Esvelt–Gemmell) under Cartagena/Nagoya–KL protocols lacking ecological clocks. |
| 099 | [`S3R3` · Ch. 68](68-s3-r3-living-vital-exposure.md) | `R3 (1,0,2)` | `{T2, T6, T7}` | Exo | Demanding tiny $p$-values that stretch $\tau\_{\mathrm{delib}}$ beyond invasion time (Crooks, Leung). |
| 100 | [`S3R3` · Ch. 68](68-s3-r3-living-vital-exposure.md) | `R3 (1,0,2)` | `{T3, T6, T7}` | Exo | Spotless port manifests while ballast water moves hundreds of live taxa (Carlton & Geller) and invasion costs triple per decade (*InvaCost*, Diagne et al.). |
| 101 | [`S3R4` · Ch. 69](69-s3-r4-living-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T6}` | Endo | Yield targets inducing fishing-through, hyperstable `CPUE` (Harley et al.), and lost asynchrony in monocultures (Renard–Tilman). |
| 102 | [`S3R4` · Ch. 69](69-s3-r4-living-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T7}` | Endo | Statutory quotas and fines triggered on biased commercial landings and shifting baselines (Pauly, Walters). |
| 103 | [`S3R4` · Ch. 69](69-s3-r4-living-epistemic-exposure.md) | `R4 (0,1,2)` | `{T4, T6, T7}` | Endo | Formal seed and bioengineering registries ignoring informal networks (90.2%, McGuire–Sperling) and bioreactor scale gradients (Lara et al.). |
| 104 | [`S3R4` · Ch. 69](69-s3-r4-living-epistemic-exposure.md) | `R4 (0,1,2)` | `{T5, T6, T7}` | Exo | Health logistics and cold chains (vaccine freezing, Matthias et al.), cluster-blind sampling, and active banned live-poultry markets (Fournié et al.). |
| 105 | [`S3R5` · Ch. 70](70-s3-r5-living-pure-epistemic.md) | `R5 (3,0,0)` | `{T1, T2, T3}` | Exo | Statistical genomics and pure experimental biology (GWAS winner's curse, Eurocentric ancestry bias, cross-ancestry transportability loss, and *in vitro* to *in vivo* translation failure). |

#### Stratum IV — Clinical, Epidemiological, Pharmacovigilant, Metascientific, and Formative Praxis (`S4` · Anchor `T2*` · `106`–`140`)

| # | Quotient / Ch. | Regime | Triple | Type / Legacy | Domain Role & Mechanism |
| :---: | :--- | :---: | :--- | :---: | :--- |
| 106 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T6}` | Exo · `L20` | Pedagogy, ZPD pacing, composite effort crowding, and formation under high-stakes exams (separating expressive craft from metrics). |
| 107 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T7}` | Exo | Architectural acoustics, Pythagorean/syntonic commas as a frame-bound analogy (`T4`), and sensory ergonomics under legal safety duty. |
| 108 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T6}` | Exo | Longitudinal medical-residency and learning clocks under performative scorecards. |
| 109 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T7}` | Exo | Pre-irreversible educational and clinical red lines anchored in tragic *anagnórisis* and the Arrow Test. |
| 110 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T6}` | Endo | Risk-stratified bedside testing (clinical *phrónēsis*) protected against biomarker gaming. |
| 111 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T7}` | Endo | Individualized dose-tail safety and informed consent under clinical accountability. |
| 112 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T6}` | Endo | Sequential titration in *kairós* and clinical rescue under timing metrics and care targets. |
| 113 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T7}` | Endo | Rapid-response escalation pairing severe triggers with out-of-band algedonic bypass / Regime III-B halt. |
| 114 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T6}` | Exo | Longitudinal clinical-outcome and competence records separating real skill gain from rubric gaming. |
| 115 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T7}` | Exo | Custodial medical charts and assessment archives guaranteeing recourse for patients and residents without permanent stigma. |
| 116 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T6}` | Exo | Stamped morbidity, mortality, and duty-hour logs resisting shift compression. |
| 117 | [`S4R1` · Ch. 71](71-s4-r1-clinical-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T7}` | Exo | Append-only clinical sentinel archives with independent incident-review custody. |
| 118 | [`S4R2` · Ch. 72](72-s4-r2-clinical-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T4}` | Endo | Diagnostic cutoffs (Pauker–Kassirer) and physiological tail framing without institutional governance. |
| 119 | [`S4R2` · Ch. 72](72-s4-r2-clinical-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T5}` | Endo | Case-definition framing coupled to epidemic doubling clocks ($R\_t$, superspreading $\hat{k}$) without institutional brakes or accountability ($k\_3 = 0$). |
| 120 | [`S4R2` · Ch. 72](72-s4-r2-clinical-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T4}` | Exo | Nosological categories mapped onto dose-tail scales in clinical archives without external audit. |
| 121 | [`S4R2` · Ch. 72](72-s4-r2-clinical-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T5}` | Exo | Case definitions tied to reporting-lag archives (*nowcasting*) vulnerable to administrative suppression. |
| 122 | [`S4R2` · Ch. 72](72-s4-r2-clinical-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T4}` | Endo | Testing bias in electronic health records (`EHR`) over therapeutic dosing scales without governance. |
| 123 | [`S4R2` · Ch. 72](72-s4-r2-clinical-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T5}` | Endo · `L17` | Outbreak surveillance: two clocks, superspreading (Lloyd-Smith), `Chao2`, *nowcasting*, and One Health spillback without `T6`/`T7`. |
| 124 | [`S4R2` · Ch. 72](72-s4-r2-clinical-governance-exposure.md) | `R2 (1,2,0)` | `{T1, T4, T5}` | Exo | Therapeutic protocol framing over clearance windows and caregiver wear without cost governance. |
| 125 | [`S4R2` · Ch. 72](72-s4-r2-clinical-governance-exposure.md) | `R2 (1,2,0)` | `{T2, T4, T5}` | Endo · `L16` | Clinical pharmacology: surrogate-endpoint traps (`CAST`), therapeutic windows (vancomycin $\mathrm{AUC}\_{24}/\mathrm{MIC}$), and split ledgers without governance. |
| 126 | [`S4R2` · Ch. 72](72-s4-r2-clinical-governance-exposure.md) | `R2 (1,2,0)` | `{T3, T4, T5}` | Exo | Pharmacokinetic dosing and toxicity records in `EHR` exposed to underreporting without accountability. |
| 127 | [`S4R3` · Ch. 73](73-s4-r3-clinical-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T6}` | Endo | Clinical-endpoint framing paired with severity tests under publication/approval targets lacking an exposure clock. |
| 128 | [`S4R3` · Ch. 73](73-s4-r3-clinical-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T7}` | Endo | Adverse-risk definitions and severe tests under legal recall duty lacking a pre-harm vital interlock. |
| 129 | [`S4R3` · Ch. 73](73-s4-r3-clinical-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T6}` | Exo | Diagnostic categories and constructs archived under journal rankings without vital margin ($k\_2 = 0$). |
| 130 | [`S4R3` · Ch. 73](73-s4-r3-clinical-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T7}` | Exo | Adverse-reaction dictionaries archived under statutory duty yet disconnected from real exposure rates. |
| 131 | [`S4R3` · Ch. 73](73-s4-r3-clinical-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T6}` | Endo · `L19` | Metascience and replication governance: publication bias, Rosenthal, Errington et al., power erosion under metric incentives (Smaldino–McElreath), *e*-BH, and scientometric drift ($k\_2 = 0$). |
| 132 | [`S4R3` · Ch. 73](73-s4-r3-clinical-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T7}` | Endo · `L18` | Post-market pharmacovigilance: rare-harm blindness $p\_{\mathrm{upper}}(n)$, sequential *e*-processes, and spontaneous-reporting databases under recall duty. |
| 133 | [`S4R3` · Ch. 73](73-s4-r3-clinical-vital-exposure.md) | `R3 (1,0,2)` | `{T1, T6, T7}` | Exo | Ethics boards and protocols framing questions under dual governance yet lacking vital clocks for cumulative harm. |
| 134 | [`S4R3` · Ch. 73](73-s4-r3-clinical-vital-exposure.md) | `R3 (1,0,2)` | `{T2, T6, T7}` | Endo | Regulatory approval gates combining tests, targets, and liability without automatic exposure halts. |
| 135 | [`S4R3` · Ch. 73](73-s4-r3-clinical-vital-exposure.md) | `R3 (1,0,2)` | `{T3, T6, T7}` | Exo | Pharmaceutical compliance records enforcing formal duties slower than irreversible patient accumulation. |
| 136 | [`S4R4` · Ch. 74](74-s4-r4-clinical-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T6}` | Exo | ICU bed queues and acuity cutoffs under turnover targets blind to arrival clustering ($\mathrm{DEFF}$) and unrecorded ambulance diversion ($\rho\_{R,Y} \ne 0$). |
| 137 | [`S4R4` · Ch. 74](74-s4-r4-clinical-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T7}` | Exo | Patient-per-nurse ratios (Aiken), RN hours per patient-day (Needleman), and stabilization clocks under legal duty without epistemic diagnosis. |
| 138 | [`S4R4` · Ch. 74](74-s4-r4-clinical-epistemic-exposure.md) | `R4 (0,1,2)` | `{T4, T6, T7}` | Exo | Algorithmic triage thresholds using medical spending as a proxy for clinical need with racial access disparity (Obermeyer et al.) and liability rules ($k\_1 = 0$). |
| 139 | [`S4R4` · Ch. 74](74-s4-r4-clinical-epistemic-exposure.md) | `R4 (0,1,2)` | `{T5, T6, T7}` | Exo | Discharge clocks and `EHR` order timestamps (Agniel et al.) under operational audit blind to non-random clinical ordering bias ($\rho\_{R,Y} \ne 0$) and exclusions ($\pi\_i \equiv 0$). |
| 140 | [`S4R5` · Ch. 75](75-s4-r5-clinical-pure-epistemic.md) | `R5 (3,0,0)` | `{T1, T2, T3}` | Endo | Randomized clinical trials and psychometrics: validity (MTMM, Borsboom), Meehl/Grove, outcome switching (Chan, COMPare), exclusion of frail cohorts (Van Spall), and FDAAA non-compliance without vital/legal brakes. |

#### Stratum V — Archival, Philological, Taphonomic, Critical, and Information-Flow Quotients (`S5` · Anchor `T3*` · `141`–`175`)

| # | Quotient / Ch. | Regime | Triple | Type / Legacy | Domain Role & Mechanism |
| :---: | :--- | :---: | :--- | :---: | :--- |
| 141 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T6}` | Exo | Standardized heritage catalogs and diplomatics (Valla, Mabillon, Duranti) against reification into metrics. |
| 142 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T7}` | Exo | Provenance zones and physical collection boundaries under illicit-export control duties (UNESCO 1970). |
| 143 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T6}` | Exo | Retention schedules and archival migration tracked under backlog-reduction targets before decay. |
| 144 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T7}` | Exo | Chronological periodization coupled to binding preservation duty before irreversible substrate loss. |
| 145 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T6}` | Exo | Calibration of biocuratorial assays against analytical drift and sensitivity relaxation from volume quotas. |
| 146 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T7}` | Exo | Provenance forensics anchored in thermal/pH specimen limits under scientific accountability. |
| 147 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T6}` | Exo | Decay-slope testing (ancient DNA, Allentoft et al.) against aggregate $R^2$ without deposit-window controls. |
| 148 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T7}` | Exo | Dating vetoes separating true physical decay from cross-site variance and window width. |
| 149 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T6}` | Endo | Cataloging, appraisal (Schellenberg), and digitization quotas under physical capacity limits vs. fragile items. |
| 150 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T7}` | Endo | Unbroken physical custody (Jenkinson), defensible deaccessioning (documented transfer), and restitution limits across $\Theta\_{\mathrm{basin}}$. |
| 151 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T6}` | Endo | Preservation triage against cellulose hydrolysis kinetics (Zou et al.) vs. green backlog dashboards. |
| 152 | [`S5R1` · Ch. 76](76-s5-r1-archival-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T7}` | Endo · `L23` | Nested taphonomic filter (Efremov, Behrensmeyer), exponential decay, unseen-species estimators (Kestemont et al.), Hájek weights, and inclusion seals. |
| 153 | [`S5R2` · Ch. 77](77-s5-r2-archival-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T4}` | Exo | Bayesian authorship stylometry (Mosteller–Wallace on *The Federalist Papers*) lacking archival custody or governance. |
| 154 | [`S5R2` · Ch. 77](77-s5-r2-archival-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T5}` | Exo | Diachronic dialect-curve tracking vulnerable to OCR smoothing and uneven survival without taphonomic controls or governance ($k\_3 = 0$). |
| 155 | [`S5R2` · Ch. 77](77-s5-r2-archival-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T4}` | Endo | Codicological stratigraphy (Gumbert) and support/ink authentication (Dead Sea Scrolls forgeries) without governance. |
| 156 | [`S5R2` · Ch. 77](77-s5-r2-archival-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T5}` | Endo | Watermarks (Briquet) and radiocarbon calibration (`IntCal20`, atmospheric plateaus) lacking veto against commercial capture. |
| 157 | [`S5R2` · Ch. 77](77-s5-r2-archival-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T4}` | Endo · `L22` | Lachmannian stemmatics, witness clustering ($\mathrm{DEFF}$), Leiden epigraphic lacunae, and neural restoration (*Ithaca*/*Aeneas*) without `T6`/`T7`. |
| 158 | [`S5R2` · Ch. 77](77-s5-r2-archival-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T5}` | Endo | Paleographic dating (Bischoff) and circularity risk $(\tau, \sigma)$ without external review or institutional governance ($k\_3 = 0$). |
| 159 | [`S5R2` · Ch. 77](77-s5-r2-archival-governance-exposure.md) | `R2 (1,2,0)` | `{T1, T4, T5}` | Exo | Physical/digital conservation engineering setting storage formats and climates without `T3` custody or governance. |
| 160 | [`S5R2` · Ch. 77](77-s5-r2-archival-governance-exposure.md) | `R2 (1,2,0)` | `{T2, T4, T5}` | Exo | Checksum integrity tests and accelerated-aging trials without custodial inventory or loss liability. |
| 161 | [`S5R2` · Ch. 77](77-s5-r2-archival-governance-exposure.md) | `R2 (1,2,0)` | `{T3, T4, T5}` | Endo | Vital conservation clocks: acidic paper (Zou), iron-gall ink (Neevel), parchment/palimpsest (Larsen, Easton), vinegar syndrome (Reilly), `OAIS`, bit-rot (Bairavasundaram), `LOCKSS`, and link-rot (Klein, Zittrain). |
| 162 | [`S5R3` · Ch. 78](78-s5-r3-archival-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T6}` | Exo | Reactive newsroom/platform taxonomies updating categories under adversarial speaker adaptation (*schema-drift amnesia*) without `T3` retention or vital clock. |
| 163 | [`S5R3` · Ch. 78](78-s5-r3-archival-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T7}` | Exo | Pre-intake review of Terms of Reference and corroboration thresholds in truth commissions (Chapman & Ball) without physical deadline protection. |
| 164 | [`S5R3` · Ch. 78](78-s5-r3-archival-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T6}` | Endo · `L25` | Media ecology, retrieval ranking (`BM25`/`DPR`), tokenization parity, and synthetic `MAD` collapse in performative loops. |
| 165 | [`S5R3` · Ch. 78](78-s5-r3-archival-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T7}` | Endo · `L24` | Critical archives, transitional justice, differentially private mirrors, and alibi records under non-retaliation. |
| 166 | [`S5R3` · Ch. 78](78-s5-r3-archival-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T6}` | Endo | Ranking audits under click bias (Joachims et al.) and adaptive overfitting in reusable holdouts (Dwork et al.). |
| 167 | [`S5R3` · Ch. 78](78-s5-r3-archival-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T7}` | Endo | Probabilistic record linkage (Fellegi–Sunter) under threshold escrow before `Chao2` estimation of casualty lists. |
| 168 | [`S5R3` · Ch. 78](78-s5-r3-archival-vital-exposure.md) | `R3 (1,0,2)` | `{T1, T6, T7}` | Exo | Freedom-of-information laws and ideological drift of transparency (Schauer, Pozen) with appeals slower than $\mathrm{TTS}\_{\mathrm{survival}}$. |
| 169 | [`S5R3` · Ch. 78](78-s5-r3-archival-vital-exposure.md) | `R3 (1,0,2)` | `{T2, T6, T7}` | Exo | Pre-archive tip routing, disinformation triage, and digital erosion of journalistic source protection (Posetti). |
| 170 | [`S5R3` · Ch. 78](78-s5-r3-archival-vital-exposure.md) | `R3 (1,0,2)` | `{T3, T6, T7}` | Endo · `L21` | Mandatory grammatical evidentiality (Aikhenvald, Faller), speech-act upgrading, `CARE`/`FPIC` gate (Carroll et al.), and relay liability. |
| 171 | [`S5R4` · Ch. 79](79-s5-r4-archival-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T6}` | Exo | Graphical integrity (Tufte, Cleveland–McGill, Heer–Bostock), omitted uncertainty (Hullman), gulfs of execution/evaluation, and cognitive-load ceilings (Cowan, Sweller, Wickens). |
| 172 | [`S5R4` · Ch. 79](79-s5-r4-archival-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T7}` | Exo | Locally calibrated human review capacity under user-harm liability against continuous alert streams (cross-referenced to [Ch. 100](100-collision-at-ten-bits-per-second.md) alongside `{T4, T5, T6}`). |
| 173 | [`S5R4` · Ch. 79](79-s5-r4-archival-epistemic-exposure.md) | `R4 (0,1,2)` | `{T4, T6, T7}` | Exo | Algorithmic content classification (Gorwa et al.), AAE dialect bias (Sap et al.), and "new governors" (Klonick) under dual governance without epistemic verification ($k\_1 = 0$). |
| 174 | [`S5R4` · Ch. 79](79-s5-r4-archival-epistemic-exposure.md) | `R4 (0,1,2)` | `{T5, T6, T7}` | Exo | Hash matching (`T5`), real-time outsourced moderation queues (Roberts, Gillespie), and recommendation amplification blind to epistemic distortion ($k\_1 = 0$). |
| 175 | [`S5R5` · Ch. 80](80-s5-r5-archival-pure-epistemic.md) | `R5 (3,0,0)` | `{T1, T2, T3}` | Endo | Bibliometrics and corpus linguistics: genre/register (Biber, Bakhtin, Miller, Swales, Bowker–Star), index coverage (Mongeon–Paul-Hus), bibliographic coupling and co-citation, *Sleeping Beauties*, and the Leiden Manifesto. |

#### Stratum VI — Strategic, Actuarial, Economic, Organizational, and Decision Quotients (`S6` · Anchor `T6*` · `176`–`210`)

| # | Quotient / Ch. | Regime | Triple | Type / Legacy | Domain Role & Mechanism |
| :---: | :--- | :---: | :--- | :---: | :--- |
| 176 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T6}` | Endo | Procyclical risk-weight boundaries under collateral feedback and performative market incentives. |
| 177 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T7}` | Exo | Consolidated statutory balance sheets anchored against parent–subsidiary liability arbitrage and off-balance-sheet debt. |
| 178 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T6}` | Endo | Shifting macroeconomic regimes paired with reactive liquidity horizons under procyclical leverage cycles. |
| 179 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T7}` | Exo | Attested `CounterInductiveReopen` (Canguilhem), threshold signatures, and independent veto blocking definitional edits from laundering past insolvency. |
| 180 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T6}` | Endo · `L28` | Cramér–Lundberg actuarial ruin, heavy-tailed breaks, volatility drag, cautious Kelly, and coherent risk (`ES`) under targets. |
| 181 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T7}` | Exo | Severe stress tests and tail reserves bound to non-truncated policyholder liability (against SPV caps). |
| 182 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T6}` | Endo | Forced-liquidation clocks ($\mathrm{TTS}\_{\mathrm{survival}} \le \mathrm{TTR}\_{\mathrm{eff}}$) and endogenous leverage cycles under performative targets. |
| 183 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T7}` | Exo | Severe detection of liquidity-stress horizons linked to statutory resolution triggers. |
| 184 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T6}` | Endo | Tracking reactive restatements (Goodhart), official statistics, and poverty axioms under political indicator pressure. |
| 185 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T7}` | Exo · `L29` | Forensic accounting: digit screens (Benford), cartel proxies, secrecy jurisdictions, and independent confirmation under `T7`. |
| 186 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T6}` | Endo | Bitemporal vintages and reclassification breaks in macroeconomic series under policy targets. |
| 187 | [`S6R1` · Ch. 81](81-s6-r1-strategic-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T7}` | Exo | Bitemporal archives bound to statutory retention limits, mandatory append-only late restatements, and anti-backdating locks. |
| 188 | [`S6R2` · Ch. 82](82-s6-r2-strategic-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T4}` | Exo | Interval-valued Snell continuation values under Walley credal intervals and `NOT_OBSERVED`/`INAPPLICABLE` split without governance ($k\_3 = 0$). |
| 189 | [`S6R2` · Ch. 82](82-s6-r2-strategic-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T5}` | Exo · `L26` | Sequential decision, pre-committed stopping, regret floors in multi-armed bandits, and real-option waiting (Dixit–Pindyck) without governance. |
| 190 | [`S6R2` · Ch. 82](82-s6-r2-strategic-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T4}` | Exo | Purely ordinal ranked search and optimal $1/e$ secretary cutoff (Lindley, Ferguson) over arrival archives without governance ($k\_3 = 0$). |
| 191 | [`S6R2` · Ch. 82](82-s6-r2-strategic-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T5}` | Exo | Non-exchangeable logs under trended arrivals (Rényi records vs. secretary collapse) and adaptive-stopping selection bias under active `T3`, without institutional governance ($k\_3 = 0$). |
| 192 | [`S6R2` · Ch. 82](82-s6-r2-strategic-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T4}` | Exo | Truncating extreme losses or dropping unpulled arms into convex scale summaries erasing catastrophic tails without governance ($k\_3 = 0$). |
| 193 | [`S6R2` · Ch. 82](82-s6-r2-strategic-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T5}` | Exo | Adaptive-stopping selection bias ($-\mathrm{Cov}(N\_i, \bar{X}\_{i,N\_i})/\mathbb{E}[N\_i]$) and propensity floors preventing `IPW` collapse on time-dependent logs without governance ($k\_3 = 0$). |
| 194 | [`S6R2` · Ch. 82](82-s6-r2-strategic-governance-exposure.md) | `R2 (1,2,0)` | `{T1, T4, T5}` | Exo | Irreversible project-boundary framing vulnerable to splitting micro-options into shell companies (*abandonment put*) below escrow triggers without governance ($k\_3 = 0$). |
| 195 | [`S6R2` · Ch. 82](82-s6-r2-strategic-governance-exposure.md) | `R2 (1,2,0)` | `{T2, T4, T5}` | Exo | Tail-risk stopping cutoffs ($\alpha\_{\mathrm{Pareto}}$) and exercise clocks failing under rival preemption or unpriced external damage rate $\dot{D}\_{\mathrm{basin}}$ without governance ($k\_3 = 0$). |
| 196 | [`S6R2` · Ch. 82](82-s6-r2-strategic-governance-exposure.md) | `R2 (1,2,0)` | `{T3, T4, T5}` | Exo | Propensity logs with `T4`/`T5` bounds failing when adaptive bias ($\mathrm{Cov}(N\_i, \bar{X}\_{i,N\_i}) \ne 0$) coincides with un-internalized liability across $\Theta\_{\mathrm{basin}}$ ($k\_3 = 0$). |
| 197 | [`S6R3` · Ch. 83](83-s6-r3-strategic-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T6}` | Endo · `L27` | Strategic classification, Stackelberg commitment, threshold inflation (Nairobi empirical evidence), and minimax risk without vital margin. |
| 198 | [`S6R3` · Ch. 83](83-s6-r3-strategic-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T7}` | Exo | Clawback escrow and Compliance DoS defense (severity-preserving triage, external trustee, and `S3*` channel) under `T7` liability without vital margin ($k\_2 = 0$). |
| 199 | [`S6R3` · Ch. 83](83-s6-r3-strategic-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T6}` | Endo | Performative fixed points (Perdomo), selective labels, and feedback archives under strategic agent response. |
| 200 | [`S6R3` · Ch. 83](83-s6-r3-strategic-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T7}` | Exo | Selective labels ($O = \mathbf{1}\lbrace f\_\theta(X) \ge \tau\rbrace$) requiring independent external registers, Manski bounds, *ex-ante* drift halts, and `FPIC` probes under `T7` liability ($k\_2 = 0$). |
| 201 | [`S6R3` · Ch. 83](83-s6-r3-strategic-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T6}` | Endo | Causal-invariance tests over selective-label archives in performative equilibrium ($k\_2 = 0$). |
| 202 | [`S6R3` · Ch. 83](83-s6-r3-strategic-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T7}` | Exo | Selective-label bias, Robust RRM, invariant causal prediction (`ICP`), and Manski bounds under `T7` liability without vital reserve ($k\_2 = 0$). |
| 203 | [`S6R3` · Ch. 83](83-s6-r3-strategic-vital-exposure.md) | `R3 (1,0,2)` | `{T1, T6, T7}` | Endo · `L30` | Corporate governance: multitask incentive crowding (Holmström–Milgrom) and limited liability under vital exposure ($k\_2 = 0$). |
| 204 | [`S6R3` · Ch. 83](83-s6-r3-strategic-vital-exposure.md) | `R3 (1,0,2)` | `{T2, T6, T7}` | Endo | Earnings bunching just above zero (Burgstahler–Dichev) and stochastic truth-telling audits (Hurwicz; Kofman–Lawarrée) under limited liability without vital buffer ($k\_2 = 0$). |
| 205 | [`S6R3` · Ch. 83](83-s6-r3-strategic-vital-exposure.md) | `R3 (1,0,2)` | `{T3, T6, T7}` | Endo | Financial-archive accruals persistence (Sloan), Hurwicz truth-telling, and bitemporal whistleblower custody (Alford, Near–Miceli, NDA/SLAPP bans, `S3*` channel) without vital margin ($k\_2 = 0$). |
| 206 | [`S6R4` · Ch. 84](84-s6-r4-strategic-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T6}` | Endo | Just-in-time supply chains and lean logistics compressing inventory and lead times under turnover targets without epistemic sensors. |
| 207 | [`S6R4` · Ch. 84](84-s6-r4-strategic-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T7}` | Exo | Operational delivery clocks and logistics penalty clauses blind to correlated network shocks ($k\_1 = 0$). |
| 208 | [`S6R4` · Ch. 84](84-s6-r4-strategic-epistemic-exposure.md) | `R4 (0,1,2)` | `{T4, T6, T7}` | Endo | Static order-size caps (`T4`) failing between checks during partial rollouts with dormant flags (Knight Capital) without `T5` rate clocks or epistemic checks ($k\_1 = 0$). |
| 209 | [`S6R4` · Ch. 84](84-s6-r4-strategic-epistemic-exposure.md) | `R4 (0,1,2)` | `{T5, T6, T7}` | Endo | High-frequency algorithmic execution (synchronized microsecond loops, `T5`) evaporating market depth without hard `T4` position ceilings or `T1`–`T3` epistemic gates ($k\_1 = 0$). |
| 210 | [`S6R5` · Ch. 85](85-s6-r5-strategic-pure-epistemic.md) | `R5 (3,0,0)` | `{T1, T2, T3}` | Exo | Causal econometrics and pure structural identification (`SUTVA`, `LATE`, weak instruments, Manski bounds, positivity, and attrition) without vital or institutional brakes. |

#### Stratum VII — Constitutional, Environmental, Forensic, Critical-Infrastructure, and Jurimetric Quotients (`S7` · Anchor `T7*` · `211`–`245`)

| # | Quotient / Ch. | Regime | Triple | Type / Legacy | Domain Role & Mechanism |
| :---: | :--- | :---: | :--- | :---: | :--- |
| 211 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T6}` | Exo | Environmental liability framing and convex harm scaling under offset markets that underprice tails. |
| 212 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T1, T4, T7}` | Endo · `L32` | Civil proof, two-circuit tort liability, constitutional supermajority core, and thin-equity barrier ($W\_{\mathrm{eq}} < L$). |
| 213 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T6}` | Exo | Statutory-horizon framing with sunset clauses under regulatory arbitrage. |
| 214 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T1, T5, T7}` | Endo | Constitutional emergency clocks and non-retroactive moratorium duties protecting minorities and future affected parties. |
| 215 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T6}` | Exo | Tail severity testing against convex loads and compensation caps turning safety thresholds into Goodhart targets. |
| 216 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T2, T4, T7}` | Endo | Dose-tail audits bound to non-preemptive tort liability against conflicted price tables. |
| 217 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T6}` | Exo | Sequential exhaustion testing on harvest and permit clocks when lobbying outpaces biological recovery. |
| 218 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T2, T5, T7}` | Endo | Sequential alarm tests bound to survival clocks and mandatory halts before regulatory lag exceeds $\mathrm{TTS}\_{\mathrm{survival}}$. |
| 219 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T6}` | Exo | Spatial registries for polycentric commons (Ostrom) and `FAIR`/`FPIC` boundaries against unconsented enclosure. |
| 220 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T3, T4, T7}` | Endo | Bitemporal environmental custody and untruncated hazard records against NDAs and shell companies. |
| 221 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T6}` | Exo · `L35` | Polycentric commons, 1992 cod collapse, hyperstability, calm-period repeal, and planetary boundaries. |
| 222 | [`S7R1` · Ch. 86](86-s7-r1-legal-keystones.md) | `R1 (1,1,1)` | `{T3, T5, T7}` | Endo | Delay-tolerant basin telemetry (`DTN`) and bitemporal witness logs against blackouts and discarded alarms. |
| 223 | [`S7R2` · Ch. 87](87-s7-r2-legal-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T4}` | Exo | Non-stationary hydroclimatic framing (Milly, Craig), `GEV`/`POT` tails (Coles, Katz, Embrechts), and Pareto–CRRA divergence cutoffs (Nordhaus) against convex structural harm without governance ($k\_3 = 0$). |
| 224 | [`S7R2` · Ch. 87](87-s7-r2-legal-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T2, T5}` | Exo | Non-stationary return periods and expected waiting time $T\_{\mathrm{EWT}}$ (Salas–Obeysekera, Serinaldi) across design life $H\_{\mathrm{hor}}$ without legal veto. |
| 225 | [`S7R2` · Ch. 87](87-s7-r2-legal-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T4}` | Exo | Regulatory baselines with censored gauge series (`T3`) and floodplain fill altering conveyance geometry without zoning vetoes or liability across $\Theta\_{\mathrm{basin}}$ ($k\_3 = 0$). |
| 226 | [`S7R2` · Ch. 87](87-s7-r2-legal-governance-exposure.md) | `R2 (2,1,0)` | `{T1, T3, T5}` | Exo | Re-dated hydrometric records under inter-annual persistence and short series without independent audit. |
| 227 | [`S7R2` · Ch. 87](87-s7-r2-legal-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T4}` | Exo | `POT`/`GEV` threshold stability across washed-out gauges and forensic high-water marks against physical freeboard. |
| 228 | [`S7R2` · Ch. 87](87-s7-r2-legal-governance-exposure.md) | `R2 (2,1,0)` | `{T2, T3, T5}` | Exo | Sequential exceedance tests on bitemporal station histories where quiet decades delay reclassification. |
| 229 | [`S7R2` · Ch. 87](87-s7-r2-legal-governance-exposure.md) | `R2 (1,2,0)` | `{T1, T4, T5}` | Exo | Levee effect (White, Di Baldassarre): raised levees and decaying collective flood memory attracting dense build-out. |
| 230 | [`S7R2` · Ch. 87](87-s7-r2-legal-governance-exposure.md) | `R2 (1,2,0)` | `{T2, T4, T5}` | Exo | Extreme exceedance testing, binary overtopping step, and the safe-development paradox (Burby; post-Katrina Kates et al.). |
| 231 | [`S7R2` · Ch. 87](87-s7-r2-legal-governance-exposure.md) | `R2 (1,2,0)` | `{T3, T4, T5}` | Exo | Flood-claim ledgers and subsidized repetitive-loss properties (`NFIP`, Michel-Kerjan) perpetuating reconstruction in hazard zones. |
| 232 | [`S7R3` · Ch. 88](88-s7-r3-legal-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T6}` | Exo | Error-cost ratios and forensic profile-database searches (latent fingerprints, Ulery et al.; PCAST) under lab quotas and plea targets without vital protection of the innocent ($k\_2 = 0$). |
| 233 | [`S7R3` · Ch. 88](88-s7-r3-legal-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T2, T7}` | Endo · `L31` | Criminal proof: forensic likelihood ratios, mass-database searches, and beyond-reasonable-doubt standard without vital buffer ($k\_2 = 0$). |
| 234 | [`S7R3` · Ch. 88](88-s7-r3-legal-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T6}` | Exo | Forensic classification and police/lab files distorted by lab quotas, plea targets, and policing-intensity bias ($\rho\_{R,Y} \ne 0$). |
| 235 | [`S7R3` · Ch. 88](88-s7-r3-legal-vital-exposure.md) | `R3 (2,0,1)` | `{T1, T3, T7}` | Endo | Physical chain of custody and evidentiary categories under judicial accountability without pre-detention review clocks. |
| 236 | [`S7R3` · Ch. 88](88-s7-r3-legal-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T6}` | Exo | Forensic-assay validation and lab archives under performative pressure for rapid reports. |
| 237 | [`S7R3` · Ch. 88](88-s7-r3-legal-vital-exposure.md) | `R3 (2,0,1)` | `{T2, T3, T7}` | Endo | Forensic likelihood ratios over broken chains of custody and lab contamination under nullity duty. |
| 238 | [`S7R3` · Ch. 88](88-s7-r3-legal-vital-exposure.md) | `R3 (1,0,2)` | `{T1, T6, T7}` | Endo | Criminal risk scoring, coerced plea bargains (pretrial detention, Dobbie et al.), and lexicographic Scanlonian side-constraints (Scanlon; Corbett-Davies et al.) without vital margin ($k\_2 = 0$). |
| 239 | [`S7R3` · Ch. 88](88-s7-r3-legal-vital-exposure.md) | `R3 (1,0,2)` | `{T2, T6, T7}` | Endo | Open calibration audits of risk scores (Chouldechova impossibility trilemma; Broward County, Larson et al.) against trade-secret opacity without vital margin ($k\_2 = 0$). |
| 240 | [`S7R3` · Ch. 88](88-s7-r3-legal-vital-exposure.md) | `R3 (1,0,2)` | `{T3, T6, T7}` | Endo | Forensic-lab corruption, Manski bounds on tainted batches, and custody seals under full governance. |
| 241 | [`S7R4` · Ch. 89](89-s7-r4-legal-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T6}` | Exo | Hurst persistence, freeboard, common-cause failures, and cost-pressure drift toward collapse walls (Rasmussen) under production targets ($k\_1 = 0$). |
| 242 | [`S7R4` · Ch. 89](89-s7-r4-legal-epistemic-exposure.md) | `R4 (0,2,1)` | `{T4, T5, T7}` | Endo · `L34` | High-hazard infrastructure (Brumadinho, Macondo, reactors): physical barriers, accident clocks, and fail-safes under legal liability. |
| 243 | [`S7R4` · Ch. 89](89-s7-r4-legal-epistemic-exposure.md) | `R4 (0,1,2)` | `{T4, T6, T7}` | Endo | Tail amplification, retry storms, and automated safety switches (Knight Capital) under dual governance without `T1`–`T3`. |
| 244 | [`S7R4` · Ch. 89](89-s7-r4-legal-epistemic-exposure.md) | `R4 (0,1,2)` | `{T5, T6, T7}` | Endo · `L33` | Distributed consensus (FLP impossibility, Byzantine resilience), storage stalls, and site reliability engineering (`SRE`). |
| 245 | [`S7R5` · Ch. 90](90-s7-r5-legal-pure-epistemic.md) | `R5 (3,0,0)` | `{T1, T2, T3}` | Exo | Jurimetrics, evidentiary auditing, and pure institutional cybernetics (docket selection bias, prediction of rulings and justice votes in Katz et al., viability diagnostics) without vital execution or binding sanction. |

*Notation scope note for Tables B.1 and B.3:* Summary entries retain each domain's native symbols locally and remain distinct from Stochology's core triad notation: $e$ in $e^{-\lambda T}$ (`S5R1`) is Euler's constant, distinct from *e*-values (`S2R3`) and *e*-BH (`S2R5`, `S4R3`), while $E$ in $(E, V, G)$ counts Epistemic guards; $R$ denotes Weibull weakest-link survival $R\_i$ (`S1R1`) or epidemiologic reproduction $R\_t$ (`S4R2`), distinct from reserve $R\_{\mathrm{res}}$ and selection indicator $R$ in $\rho\_{R,Y}$; $S$ denotes taphonomic survival filter $P(S \mid A)$ (`S5R1`) or Beer's sporadic audit channel $S3^\ast$ (`S3R1`, `S6R3`, distinct from the algedonic bypass), distinct from triad coordinates $S\_{\mathrm{epi}}, S\_{\mathrm{vital}}, S\_{\mathrm{gov}}$ and strata `S1`–`S7`; $\rho$ denotes data-defect correlation $\rho\_{R,Y}$ (`S2R5`, `S4R3`), distinct from queue utilization and intra-cluster correlation; and $\tau$ denotes predicate thresholds $\boldsymbol{\tau}$ (`§B.1`), committee latency $\tau\_{\mathrm{bureaucratic}}$ (`§B.1`), Lyapunov horizon $\tau\_{\mathrm{Lyap}}$ (`S1R2`), or stemma tree $\tau$ (`S5R2`). In Table B.3, $(k\_1, k\_2, k\_3)$ counts local epistemic, vital, and governance guards (distinct from superspreading dispersion $\hat{k}$ in `S4R2` and carrying capacity $K\_{\mathrm{cap}}$ in `S3R2`); cubic wind-power flux $W^3$ (`S1R2`) is distinct from limited-liability equity $W\_{\mathrm{eq}}$ (`S7R1`); allostatic reserve $m(0)$ (`S3R1`) is distinct from step margin $m\_\ast$ (§B.1); expected waiting time $T\_{\mathrm{EWT}}$ (`S7R2`) is distinct from guard sites $T\_1$–$T\_7$ and seal time $t\_{\mathrm{disp}}$ (`S2R3`); Newtonian $G$ (`S1R5`) is distinct from the governance count `G`; $\alpha$-spending (`S2R2`) is distinct from tail exponent $\alpha\_{\mathrm{Pareto}}$ (`S6R2`); design life $H\_{\mathrm{hor}}$ (`S7R2`) is distinct from cone homomorphism $\mathcal{H}$ (§B.2); and zero-event upper risk bound $p\_{\mathrm{upper}}(n)$ (`S4R3`) is distinct from frequentist $p$-values (`S3R3`).
