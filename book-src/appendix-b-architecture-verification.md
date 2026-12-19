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
    <text x="2" y="104" fill="var(--logo-meta, #475569)" font-family="ui-monospace, 'Cascadia Code', monospace" font-size="10.8" font-weight="600" letter-spacing="0.65">GRAMMAR OF AIM · SEVEN GUARD SITES · THIRTY-FIVE QUOTIENTS (245 CONFIGS)</text>
  </g>
  </svg>
</figure>

The formal syntax layer for trajectory admissibility and the combinatorial layer indexing $245$ stratum-triple configurations across seven strata and thirty-five canonical quotient chapters appear below; conceptual and empirical arguments sit in the main chapters and govern wherever an appendix and a chapter disagree; closed-form operators sit in [Appendix A](appendix-a-mathematics.md) and vocabulary in [Appendix E](appendix-e-lexicon.md).

---

## B.1 The Grammar of Aim — Syntax Layer and Acceptance Predicate

The grammar operates transversally over trajectories: lexicon, productions, and predicate sit across the whole circuit rather than any single plane or stage.

The grammar owns **syntax and acceptance, never dynamics**. Its lexicon is three planes, the three axes of the Nuclear Triad, and the **seven guard sites**, one per constitutive tension, partitioned $3/2/2$ over $(S\_{\mathrm{epi}}, S\_{\mathrm{vital}}, S\_{\mathrm{gov}})$. A step of the loop is a **shot**: a control tape (*télos*) paired with a contingency tape (*skopós*). A guarded trajectory is a **sentence**, sealed over an append-only record: a derivation cannot be revised after its verdict and still presented as the same derivation.

The predicate evaluates five non-commuting stages (after a static pre-stage axis-compatibility check) and returns one of four verdicts. On a single step, strict stage precedence yields: `Unparsable` (quarantine for structural, budget, threshold-invariant, reopening, coverage, or finiteness faults in Stages one through three, as well as missing or fold-incoherent declarations in Stages four and five, naming the defect), `Collapse` (Stage four breach, carrying proposition, site, and step), `Boundary` (Stage five clearance inside the near-critical band, naming weakest site and margin), and `Interior` (full clearance above the band). Across a multi-step trajectory sentence, Pass one enforces Stages one through three across all steps so structural, coverage, or finiteness `Unparsable` faults anywhere in the trace strictly preempt every step, whereas Pass two evaluates Stages four and five step by step, halting at the earliest Stage-four or Stage-five `Unparsable` (`Skeleton`) or `Collapse`. `Collapse` inherits the Triad's $2^3 = 8$-cell boolean cube (specifically its $2^3 - 1 = 7$ non-empty breach cells, with $(0, 0, 0)$ corresponding to zero-breach `Boundary` or `Interior`), while `Unparsable` prevents unparsed, non-finite, or unguarded traces from masquerading as physical catastrophes. Importantly, the five-stage predicate governs static syntax and sealed-tape acceptance only and is **blind to live clocks and alarms**; during live operation, `Regime III-B` (Algedonic Halt) preempts `Regime III-A` and `CounterInductiveReopen`, releasing only pre-escrowed defensive buffers $B\_{\mathrm{def}}$ while engaging persistent non-expiring one-way $T\_7$ halt latches ([Ch. 97](97-the-hijacked-kairos-and-exception.md), [Ch. 99](99-unsealing-the-vault-after-impact.md)).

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

1. *Skeleton.* An empty derivation, a step missing its attested control tape, a post-$\texttt{halt}$ step, an out-of-scope write or delegation, an unauthorized read, an exceeded budget, a non-finite control-tape scalar or declared threshold ($\mathrm{NaN}, \pm\infty$ in $L, U, C\_{\mathrm{cap}}, R\_{\mathrm{res}}, \tau\_{\mathrm{acc}}, \delta\_{\mathrm{band}}$, or budget quantities), or a control tape or threshold violating a declared invariant (inverted bounds $L > U$, non-positive provisioned capacity $C\_{\mathrm{cap}} \le 0$, negative reserve $R\_{\mathrm{res}} < 0$, or non-positive frontier band width $\delta\_{\mathrm{band}} \le 0$) returns `Unparsable` naming the defect (`Skeleton` for structural or threshold-invariant faults, `BudgetExceeded` for derivation overruns). Distinct from opportunistic syntax faults, an attested counter-inductive frame reopening ($\texttt{reopen}$) returns a dedicated `CounterInductiveReopen` quarantine reason under `Unparsable` until forward bounds are re-sealed; resuming downstream requires custodian-borne escalating reopening bond $\tau\_{\mathrm{reopen}}(r\_{\mathrm{om}}) = 2^{r\_{\mathrm{om}}}\tau\_{\min} > 0$ ($r\_{\mathrm{om}}$ resetting under clean window $H\_{\mathrm{clean}}$), bankruptcy-remote ring-fenced escrow $W\_{\mathrm{reopen}} = W\_{\mathrm{escrow}} - W\_{\mathrm{claw}} \ge W\_{\mathrm{reopen},\min} > 0$ with append-only `SHA-256`/HMAC lineage chaining, an independent $k\_{\mathrm{thr}}$-of-$n\_{\mathrm{cust}}$ `FROST` quorum ($2 \le k\_{\mathrm{thr}} \le n\_{\mathrm{cust}}$; Komlo & Goldberg 2021), disjoint out-of-sample *e*-process / pre-committed combining rule / hard lifetime cap $M\_{\mathrm{life}}$, $\delta\_{\mathrm{status}} = 0$ external witness attestation, and pre-registered refutability bounds inside $C\_{\mathrm{human}}$ ([Ch. 93](93-fracturing-the-frame-before-the-seal.md), [Ch. 99](99-unsealing-the-vault-after-impact.md)). Fold-attainment coherence of a declared site, proposition, and step is checked in Stages four and five (after Stages two and four establish axial coverage and $m\_\ast$). An ill-formed input is quarantined as `Unparsable` rather than judged as a valid trajectory.
2. *Totality of the annotation.* Each triad axis $(S\_{\mathrm{epi}}, S\_{\mathrm{vital}}, S\_{\mathrm{gov}})$, partitioned $3/2/2$ across $\lbrace T\_1, T\_2, T\_3\rbrace$, $\lbrace T\_4, T\_5\rbrace$, and $\lbrace T\_6, T\_7\rbrace$, must carry at least one populated guard reading; an unguarded axis returns `Unparsable` naming the missing axial coverage (`AxialCoverage`).
3. *Finiteness.* Any non-finite margin in $\mathbf{m}\_t$ or remaining numerical step reading ($\mathrm{NaN}, \pm\infty$) returns `Unparsable` naming the non-finite margin defect (`MarginMissing`), because otherwise a missing number could silently compare false against a threshold and pass every guard it touches. A missing number must be louder than a bad one.
4. *The Leontief fold.* Axis scores $s\_a = \min\_{j \in a} m\_j$ ($a \in \lbrace\mathrm{epi}, \mathrm{vital}, \mathrm{gov}\rbrace$) fold to $m\_\ast = \min(s\_{\mathrm{epi}}, s\_{\mathrm{vital}}, s\_{\mathrm{gov}})$. If $m\_\ast < \tau\_{\mathrm{acc}}$, the predicate returns `Collapse` naming the proposition, a site $T\_j$ on a minimizing axis attaining $m\_\ast$, and step $t$ (or `Unparsable` with reason `Skeleton` if the declared site, proposition, or step is missing or the declared site sits on an axis strictly above $m\_\ast$). Only when $m\_\ast \ge \tau\_{\mathrm{acc}}$ does evaluation enter Stage five. This per-step fold over sealed margins is not the strictly *ex post* trajectory co-diagnostic $\mathcal{D}\_{\mathrm{diag}} = (M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}})$ (nor the interference-discounted $\mathcal{D}\_{\mathrm{diag}}^{\mathrm{eff}} = (\min\_a S\_a^{\mathrm{eff}}, \Theta\_{\mathrm{basin}}^{\mathrm{eff}})$ with $\Lambda\_{ab}, \lambda\_{a \to \mathrm{basin}}$, where $S\_{\mathrm{vital}}$ folds over pre-absorption steps $\mathcal{T}\_{\mathrm{pre}}$ alongside a separate structural ruin indicator; [Ch. 99](99-unsealing-the-vault-after-impact.md)): the grammar invokes the fold per step and leaves trajectory diagnosis to the retrospective level.
5. *The frontier band.* For $\delta\_{\mathrm{band}} > 0$ (validated in Stage one, and specializing under shifted margins $\tilde{m}\_j = m\_j - \tau\_j$ to $\tau\_{\mathrm{acc}} = 0$, $\delta\_{\mathrm{band}} = \tau$), if $\tau\_{\mathrm{acc}} \le m\_\ast < \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$, the predicate returns `Boundary` naming a site $T\_j$ on an axis attaining $m\_\ast$ and its margin $m\_\ast$ (or `Unparsable` with reason `Skeleton` if the declared site is missing or sits on an axis strictly above $m\_\ast$); when $m\_\ast \ge \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$, it returns `Interior` (naming no breached site or proposition).

Composed over an $N$-step trajectory sentence $\mathcal{S} = (\sigma\_1, \dots, \sigma\_N)$ ($N \ge 1$) without reading $\mathcal{D}\_{\mathrm{diag}}$ or $\mathcal{D}\_{\mathrm{diag}}^{\mathrm{eff}}$, Pass one parses the $\mathrm{LL}(1)$ skeleton and runs Stages one through three across every step $\sigma\_1, \dots, \sigma\_N$ before any step enters Stage four, returning the earliest `Unparsable` under step-major order ($t$ outer, stages one through three inner, distinguishing e.g. step-1 `MarginMissing` ahead of step-2 `Skeleton` from stage-major order) so structural, coverage, or finiteness defects anywhere in $\mathcal{S}$ strictly preempt `Collapse`. Pass two then applies Stages four and five step by step from each step's own sealed state, stopping at the earliest Stage-four or Stage-five `Unparsable` (`Skeleton`) or `Collapse`. If all $N$ steps clear Stage four without `Unparsable` or `Collapse`, the sentence returns `Boundary` citing the step-minimal near-critical margin $\min\_{1 \le t \le N} m\_{\ast, t} \in [\tau\_{\mathrm{acc}}, \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}})$ and the attaining site of the earliest minimizing step if at least one step lies in the band, and returns `Interior` only when every step satisfies $m\_{\ast, t} \ge \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$.

**Contingency, prefix, and stage non-commutation.** At every step $t$, $\mathcal{A}\_{\mathrm{step}}$ reads only the sealed control tape $\mathbf{u}\_t$, margins $\mathbf{m}\_t$, and thresholds $\boldsymbol{\tau}$, never $\mathbf{w}\_t$ (*skopós*) or unsealed history: neither an accurate hit nor prior steps alter a step verdict unless pre-sealed into $\mathbf{u}\_t$, making Antipater's separation of *télos* and *skopós* a formal invariance, and the five stages do not commute under permutation.

*Proof.* (i) *Contingency and prefix invariance:* Stages one through five inspect $\mathbf{u}\_t$ solely through attestation, finiteness, bounds, capacity, reserve, budget, and scope, and inspect $\mathbf{m}\_t$ solely for finiteness and $\min$, sealing $\mathbf{w}\_t$ unread in every verdict branch. Hence $\mathcal{A}\_{\mathrm{step}}(\mathbf{u}\_t, \mathbf{w}\_t, \mathbf{m}\_t; \boldsymbol{\tau}) = \mathcal{A}\_{\mathrm{step}}(\mathbf{u}\_t, \mathbf{w}^{\prime}\_t, \mathbf{m}\_t; \boldsymbol{\tau})$ for any $\mathbf{w}^{\prime}\_t$ (and likewise across $\mathcal{A}(\mathcal{S}; \boldsymbol{\tau})$), and two admissible transcripts sharing $(\mathbf{u}\_t, \mathbf{m}\_t)$ at step $t$ return identical verdicts regardless of prior history unless pre-recorded into $\mathbf{u}\_t$. (ii) *Stage non-commutation:* Moving Stages four and five ahead of Stage one clears attested $\texttt{reopen}$ probes as `Interior` whenever provisional margins satisfy $m\_\ast \ge \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$; moving Stage five ahead of Stage four turns a valid `Collapse` ($m\_\ast < \tau\_{\mathrm{acc}}$) into `Interior` when Stage five retains its lower guard ($\tau\_{\mathrm{acc}} \le m\_\ast < \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$, defaulting to `Interior` whenever the band condition fails), or into `Boundary` when Stage five drops its lower guard ($m\_\ast < \tau\_{\mathrm{acc}} + \delta\_{\mathrm{band}}$, unguarded); moving **both** Stages four and five ahead of Stage three lets $\mathrm{NaN}$ fail `<` threshold checks silently and fall through to `Interior` (moving Stage four alone ahead of Stage three still triggers Stage three's `MarginMissing`; [Ch. 92](92-sealed-bow-and-uncommuted-verdict.md)); and moving Stage three ahead of Stage two treats an empty axis ($\min \emptyset$) as a numerical singularity rather than missing axial coverage. ∎

## B.2 The Multilayer Graph — 245 Configurations, 7 Strata, 5 Exposure Regimes, 35 Quotient Chapters

The combinatorial layer crosses the seven integrative strata $S\_1$–$S\_7$ (each fixed to one anchor guard site as a **designation recorded rather than derived**: $S\_1 \leftrightarrow T\_5$, $S\_2 \leftrightarrow T\_1$, $S\_3 \leftrightarrow T\_4$, $S\_4 \leftrightarrow T\_2$, $S\_5 \leftrightarrow T\_3$, $S\_6 \leftrightarrow T\_6$, and $S\_7 \leftrightarrow T\_7$) with the $\binom{7}{3} = 35$ guard triples, forming the orthogonal product $\mathcal{M} = \mathcal{S} \times \binom{\mathcal{T}}{3}$ of size $7 \times 35 = 245$. Canonical projection $\pi : (S\_i, g) \mapsto \bigl(S\_i, \mathrm{Regime}\_{\mathrm{Vandermonde}}(g)\bigr)$ maps each stratum onto the five mutually exclusive Vandermonde exposure regimes (`R1`–`R5`, with fiber counts `12 + 9 + 9 + 4 + 1 = 35`), giving $7 \times 5 = 35$ quotient chapters `S1R1`–`S7R5` across Chapters `51`–`85`. Within each stratum $S\_i$, the $35$ triples split relative to $T^\ast(S\_i)$ into $15$ endogenous ($T^\ast(S\_i) \in g$) and $20$ exogenous ($T^\ast(S\_i) \notin g$) configurations, yielding $105 + 140 = 245$ across all seven strata.

Two coupled graph layers organize those quotients and configurations: $\mathcal{G}\_1$ is the $35$-node acyclic dependency DAG printed by each chapter's ancestor blockquote (`83` directed edges, rooted uniquely at `S1R1` with $\text{in-degree} = 0$ and ending in eight terminal sinks `S1R3`, `S3R3`, `S4R4`, `S4R5`, `S5R4`, `S7R2`, `S7R4`, `S7R5`, with $|\mathrm{Cone}(S\_7 R\_1)| = 12$ and $|\mathrm{Cone}(S\_7 R\_5)| = 24$), partitioning the $245$ configurations of the product ladder $P\_7 \square J(7, 3)$ ($1{,}680$ edges) and full product $K\_7 \square J(7, 3)$ ($18$-regular, $2{,}205$ edges) into quotient fibers as a set-level dependency and inheritance relation (encoding inter-chapter dependency cones $\mathrm{Cone}(Q\_i)$ and the monotone cone fold $\mathcal{H}(Q\_i) = \min\_{Q\_j \in \mathrm{Cone}(Q\_i)} M\_{\mathrm{Leontief}}(Q\_j)$ of [Appendix A.6](appendix-a-mathematics.md), rather than an adjacency-preserving graph homomorphism from $P\_7 \square J(7, 3)$, since Johnson-adjacent triples across distinct regimes need not be adjacent in $\mathcal{G}\_1$ and DAG edges such as `S7R1` to `S7R5` express dependency inheritance rather than Johnson adjacency); and $\mathcal{G}\_2 = J(7, 3)$ is the horizontal Johnson graph inside every stratum (all $\binom{7}{3} = 35$ guard triples connected whenever two triples share exactly two active guards), regular of degree $3(7 - 3) = 12$ ($210$ edges), whose induced subgraphs ($K\_3 \square K\_2 \square K\_2$ for `R1`, $J(5, 3) \setminus \lbrace \lbrace T\_1, T\_2, T\_3\rbrace\rbrace$ literally for `R2` and isomorphically for `R3` under $\lbrace T\_4, T\_5\rbrace \leftrightarrow \lbrace T\_6, T\_7\rbrace$, $K\_4$ for `R4`, and $K\_1$ for `R5`) structure each chapter's sections.

Unlike Stage two's per-axis trajectory requirement, a `0` entry in Table B.1's $(E, V, G)$ signatures records only a zero local guard count ($k\_a = 0$ in a triple of that regime fiber, inherited upstream across its parents in $\mathcal{G}\_1$ via $\mathrm{Cone}(Q\_i)$), never setting normalized trajectory axis score $S\_a = 0$ and never triggering Stage-2 `Unparsable` syntactic rejection.

### Table B.1 — Complete 35-Quotient Multilayer Knowledge Graph Mapping (Part V)

| Quotient | Ch | Stratum | Anchor | Regime | Signatures (E,V,G) | Fiber (Endo/Exo) | Absorbs Legacy | Chapter Focus & Canonical Isomorphism |
| :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :--- |
| `S1R1` | 51 | `S1` | `T5` | Trans-Triadic Keystone | `(1,1,1)` | `12 (6/6)` | `L01, L05` | Two-tape separation (`télos`/`skopós`), $\mathrm{TTS}\_{\mathrm{survival}} > \mathrm{TTR}\_{\mathrm{eff}}$, Griffith crack $a\_c$, and Weibull weakest link $\min\_i R\_i$ |
| `S1R2` | 52 | `S1` | `T5` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (6/3)` | `L04` | Lorenz Lyapunov horizon $\tau\_{\mathrm{Lyap}}$, subgrid closure, 4D-Var/CRPS assimilation, and ungoverned forecast thresholds |
| `S1R3` | 53 | `S1` | `T5` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (0/9)` | `—` | Target-driven engineering, materials certification, patent races, and safety compliance without physical survival slack |
| `S1R4` | 54 | `S1` | `T5` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (3/1)` | `L02, L03` | Kingman heavy-traffic hyperbola, Motter–Lai cascade tolerance $\alpha\_{\mathrm{tol}}$, Wirtinger–RCC ceiling, and Anderson–Morley 1-hop budget |
| `S1R5` | 55 | `S1` | `T5` | Pure Epistemic Concentration | `(3,0,0)` | `1 (0/1)` | `—` | Pure experimental physics and system identification (`{T1, T2, T3}`) isolated from physical irreversibility and stewardship |
| `S2R1` | 56 | `S2` | `T1` | Trans-Triadic Keystone | `(1,1,1)` | `12 (4/8)` | `L08` | BIPM GUM Type A vs. Type B uncertainty, Bregman Pythagorean inequality, and CORP–PAV Moreau/cone calibration |
| `S2R2` | 57 | `S2` | `T1` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (5/4)` | `L06, L07` | Rice undecidability, Girard linear/affine resource types, Walley credal bounds, Manski missingness, and Stevens/Goff scale invariance |
| `S2R3` | 58 | `S2` | `T1` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (5/4)` | `L10` | Kerckhoffs–Shannon secrecy, Dolev–Yao adversary, ZK soundness *e*-values, `FROST` atomic nonces, and silicon side channels |
| `S2R4` | 59 | `S2` | `T1` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (0/4)` | `—` | Real-time control loops, deterministic automation, and operational protocols without empirical framing or archival self-audit |
| `S2R5` | 60 | `S2` | `T1` | Pure Epistemic Concentration | `(3,0,0)` | `1 (1/0)` | `L09` | Fisher randomization, additive Kish–Moulton $\mathrm{DEFF}\_{\mathrm{total}}$, hierarchical $\mathrm{DER}\_k$, Meng's $\rho\_{R,Y}$, and *e*-BH multiverse screening |
| `S3R1` | 61 | `S3` | `T4` | Trans-Triadic Keystone | `(1,1,1)` | `12 (6/6)` | `L11, L12, L13` | Hopfield–Ninio–McKeithan kinetic proofreading, Waddington *chreod*/Kramers escape, and two-signal conjunctive immune gate + `S3*` |
| `S3R2` | 62 | `S3` | `T4` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (6/3)` | `L14, L15` | Hennig cladistics, Bowker–Star residual bins, Alroy synonym flux, `BFO` continuants/transitive relations, and Signor–Lipps / Strauss–Sadler range extension |
| `S3R3` | 63 | `S3` | `T4` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (0/9)` | `—` | Biodiversity governance, CITES/Red List regulatory lag, genetic patents, and bureaucratic biosafety below biological doubling times |
| `S3R4` | 64 | `S3` | `T4` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (3/1)` | `—` | Agroecology, industrial fisheries yields, forestry, and operational bioengineering under unmeasured ecological selection |
| `S3R5` | 65 | `S3` | `T4` | Pure Epistemic Concentration | `(3,0,0)` | `1 (0/1)` | `—` | Statistical genomics, GWAS winner's curse, reference-ancestry bias, and *in vitro* biological inference without somatic or stewardship guards |
| `S4R1` | 66 | `S4` | `T2` | Trans-Triadic Keystone | `(1,1,1)` | `12 (4/8)` | `L20` | Tragic *hamartía*/*anagnórisis*, Chevallard–Messick anti-Goodhart audit, Vygotsky ZPD, and applied aesthetic/acoustic judgment |
| `S4R2` | 67 | `S4` | `T2` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (5/4)` | `L16, L17` | Pauker–Kassirer vs. split-ledger cutoff $p^\ast\_{\mathrm{inst}}$, therapeutic index tail ratios, Kermack–McKendrick $R\_t$, and `Chao2` ascertainment |
| `S4R3` | 68 | `S4` | `T2` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (5/4)` | `L18, L19` | Hill (1965) nine causal viewpoints, spontaneous-reporting $\rho\_{R,Y}$, Ioannidis $\mathrm{PPV}$, Smaldino–McElreath selection, and *e*-BH FDR control |
| `S4R4` | 69 | `S4` | `T2` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (0/4)` | `—` | Hospital triage, emergency clinical protocols, and ICU bed-capacity operations running under unmeasured archival exclusions |
| `S4R5` | 70 | `S4` | `T2` | Pure Epistemic Concentration | `(3,0,0)` | `1 (1/0)` | `—` | Randomized clinical trials, pure psychometrics, and diagnostic test severity isolated from care exhaustion and liability |
| `S5R1` | 71 | `S5` | `T3` | Trans-Triadic Keystone | `(1,1,1)` | `12 (4/8)` | `L23` | Efremov taphonomic filter $P(S \mid A)$, window decay $S(T) = e^{-\lambda T}$, survival reweighting, and inclusion-rule seals |
| `S5R2` | 72 | `S5` | `T3` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (5/4)` | `L22` | Lachmann *stemma codicum*, fixed-point $(\tau, \sigma)$ error severity, and Leiden epigraphic `[...]` combinatorics $A^k$ |
| `S5R3` | 73 | `S5` | `T3` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (5/4)` | `L21, L24, L25` | Grammatical evidentials, Fricker testimonial justice, Trouillot/Stoler archival grain, and Innis/recommender performative amplification |
| `S5R4` | 74 | `S5` | `T3` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (0/4)` | `—` | Information-flow infrastructures, visual-architectural design (Tufte, Norman), and automated moderation under blind archives |
| `S5R5` | 75 | `S5` | `T3` | Pure Epistemic Concentration | `(3,0,0)` | `1 (1/0)` | `—` | Bibliometrics, corpus linguistics, and forensic archival science (`{T1, T2, T3}`) decoupled from physical capacity and institutional governance |
| `S6R1` | 76 | `S6` | `T6` | Trans-Triadic Keystone | `(1,1,1)` | `12 (6/6)` | `L28, L29` | Cramér–Lundberg ruin, coherent Expected Shortfall, endogenous leverage cycles, Pacioli double-entry conservation, and Sen poverty axioms |
| `S6R2` | 77 | `S6` | `T6` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (0/9)` | `L26` | Wald SPRT boundaries, Gittins bandit index, and Dixit–Pindyck irreversible option value without performative or liability guards |
| `S6R3` | 78 | `S6` | `T6` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (6/3)` | `L27, L30` | Perdomo performative stability, minimax adversarial classification, Holmström–Milgrom multitask distortion, Hurwicz incentives, and Innes liability |
| `S6R4` | 79 | `S6` | `T6` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (3/1)` | `—` | Just-in-time supply chains, lean logistics, and high-frequency execution governed by tight schedules and contracts without archival error bounds |
| `S6R5` | 80 | `S6` | `T6` | Pure Epistemic Concentration | `(3,0,0)` | `1 (0/1)` | `—` | Causal econometrics, structural identification, and pure official statistics (`{T1, T2, T3}`) stripped of solvency and governance buffers |
| `S7R1` | 81 | `S7` | `T7` | Trans-Triadic Keystone | `(1,1,1)` | `12 (6/6)` | `L32, L35` | Learned Hand $B < P \cdot L$ with tail amplification, constitutional supermajority status-quo lock, Ostrom 8 principles, and planetary boundaries |
| `S7R2` | 82 | `S7` | `T7` | Governance Axial Exposure | `(2,1,0), (1,2,0)` | `9 (0/9)` | `—` | Environmental risk modeling, flood hydrology, and unmandated land-use planning lacking statutory veto and spillover liability |
| `S7R3` | 83 | `S7` | `T7` | Vital Axial Exposure | `(2,0,1), (1,0,2)` | `9 (6/3)` | `L31` | Blackstone asymmetric error loss, likelihood-ratio forensic weight, and chain-of-custody seals under saturated defender queues |
| `S7R4` | 84 | `S7` | `T7` | Epistemic Axial Exposure | `(0,2,1), (0,1,2)` | `4 (3/1)` | `L33, L34` | FLP impossibility, Castro–Liskov $3f+1$, 1-hop Byzantine CRDT rehabilitation, Perrow tight coupling, Rasmussen drift, and hardwired SCRAM |
| `S7R5` | 85 | `S7` | `T7` | Pure Epistemic Concentration | `(3,0,0)` | `1 (0/1)` | `—` | Jurimetrics, evidentiary auditing, and pure regulatory evaluation (`{T1, T2, T3}`) separated from enforcement latency and accountability |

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

*Notation scope note for Table B.1:* Summary entries retain each domain's native symbols locally and remain distinct from Stochology's core triad notation: $e$ in $e^{-\lambda T}$ (`S5R1`) is Euler's constant, distinct from *e*-values (`S2R3`) and *e*-BH (`S2R5`, `S4R3`), while $E$ in $(E, V, G)$ counts Epistemic guards; $R$ denotes Weibull weakest-link survival $R\_i$ (`S1R1`) or epidemiologic reproduction $R\_t$ (`S4R2`), distinct from reserve $R\_{\mathrm{res}}$ and selection indicator $R$ in $\rho\_{R,Y}$; $S$ denotes taphonomic survival filter $P(S \mid A)$ (`S5R1`) or Beer algedonic channel $S3^\ast$ (`S3R1`), distinct from triad coordinates $S\_{\mathrm{epi}}, S\_{\mathrm{vital}}, S\_{\mathrm{gov}}$ and strata `S1`–`S7`; $\rho$ denotes data-defect correlation $\rho\_{R,Y}$ (`S2R5`, `S4R3`), distinct from queue utilization and intra-cluster correlation; and $\tau$ denotes predicate thresholds $\boldsymbol{\tau}$ (`§B.1`), committee latency $\tau\_{\mathrm{bureaucratic}}$ (`§B.1`), Lyapunov horizon $\tau\_{\mathrm{Lyap}}$ (`S1R2`), or stemma tree $\tau$ (`S5R2`).
