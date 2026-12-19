# Stratum 0 — Where the Strata Meet

A flood gauge records water height in meters, a hospital tracks intensive-care bed occupancy, a court archive seals provenance timestamps, and a utility bond prices default risk. Studying each domain inside its own shelf clarifies local rules, yet real institutional crises rarely remain inside one shelf. They travel across three shelves at once: a forcing stratum, a mediating stratum (or its absence), and a receiving stratum.

Before entering Strata I through VII individually (Chapters 56 to 90), the five chapters of **Stratum 0** (Chapters 51 to 55) map the **dual combinatorial layer** of Part V: all $\binom{7}{3} = 35$ unordered stratum-triples $\lbrace S\_x, S\_y, S\_z\rbrace \in \binom{\mathcal{S}}{3}$ formed from the seven strata $\mathcal{S} = \lbrace S\_1, \dots, S\_7\rbrace$.

Here is how those five meta-quotient chapters divide the thirty-five cross-stratum couplings: [S0R1 (Trans-Triadic Keystone)](51-s0-r1-meta-keystones.md), [S0R2 (Governance Axial Exposure)](52-s0-r2-meta-governance-exposure.md), [S0R3 (Vital Axial Exposure)](53-s0-r3-meta-vital-exposure.md), [S0R4 (Epistemic Axial Exposure)](54-s0-r4-meta-epistemic-exposure.md), and [S0R5 (Pure Epistemic Concentration)](55-s0-r5-meta-pure-epistemic.md).

## Why Stratum 0 adds no eighth guard site

Three planes ($P = 3$: World $P\_1$, Archive $P\_2$, Institution $P\_3$) fix $n(P) = P(P - 1) + 1 = 7$ guard sites ($T\_1$ through $T\_7$). Introducing an eighth homogeneous stratum with an eighth anchor site ($T\_0$ or $T\_8$) would break that circuit count, which uniquely solves $b(n) = \binom{n}{3}/n = 5$ among integers $n \ge 3$ at $n = 7$ ([Appendix A](appendix-a-mathematics.md) §A.6; [Ch. 101](101-arrows-that-bend-the-strata.md) §4).

Stratum 0 therefore **adds zero guard sites and zero planes**. Instead, it forms the exact **dual** of the intra-stratum product $\mathcal{S} \times \binom{\mathcal{T}}{3}$:

$$\mathcal{M}\_{\mathrm{V}} := \underbrace{\binom{\mathcal{S}}{3}}\_{\mathcal{M}\_0\text{ (}S\_0\text{, }35\text{ meta-configs)}} \;\sqcup\; \underbrace{\left(\mathcal{S} \times \binom{\mathcal{T}}{3}\right)}\_{\mathcal{M}\_{1..7}\text{ (}S\_1\text{–}S\_7\text{, }7 \times 35 = 245\text{)}}, \qquad |\mathcal{M}\_{\mathrm{V}}| = 35 + 245 = 280.$$

Rather than multiplying $\binom{\mathcal{S}}{3} \times \binom{\mathcal{T}}{3}$ into $35 \times 35 = 1{,}225$ redundant cells that would overwhelm deliberate human attention ($\approx 10\text{ bits/s}$; Zheng & Meister 2025), Stratum 0 pairs each stratum-triple with the triple of its own anchor sites via the canonical **diagonal embedding** $\iota\_\Delta$:

$$\iota\_\Delta\bigl(\lbrace S\_x, S\_y, S\_z\rbrace\bigr) := \Bigl(\lbrace S\_x, S\_y, S\_z\rbrace,\; \lbrace T^\ast(S\_x), T^\ast(S\_y), T^\ast(S\_z)\rbrace\Bigr).$$

Because the stratum-to-anchor mapping ($S\_1 \leftrightarrow T\_5$, $S\_2 \leftrightarrow T\_1$, $S\_3 \leftrightarrow T\_4$, $S\_4 \leftrightarrow T\_2$, $S\_5 \leftrightarrow T\_3$, $S\_6 \leftrightarrow T\_6$, $S\_7 \leftrightarrow T\_7$) is a **designation recorded rather than derived**, this embedding induces a $(3, 2, 2)$ partition on $\mathcal{S}$ itself: three epistemic-anchored strata ($\mathcal{S}\_E = \lbrace S\_2, S\_4, S\_5\rbrace$), two vital-anchored strata ($\mathcal{S}\_V = \lbrace S\_1, S\_3\rbrace$), and two governance-anchored strata ($\mathcal{S}\_G = \lbrace S\_6, S\_7\rbrace$). Sorting the thirty-five stratum-triples by their induced signature $(k\_1, k\_2, k\_3) := (E, V, G)$ reproduces the exact Vandermonde partition $12 + 9 + 9 + 4 + 1 = 35$ inside Stratum 0.

## Dual symmetries: participation and vertical span

Two exact structural symmetries govern $\mathcal{M}\_0$:

1. **Johnson duality and `15/20` stratum participation.** Connecting two stratum-triples whenever they share exactly two strata produces the dual Johnson graph $J\_{\mathcal{S}}(7, 3) \cong J\_{\mathcal{T}}(7, 3)$ ($35$ vertices, $12$-regular, $210$ edges). Replacing single-anchor endogeneity, every stratum $S\_i \in \lbrace S\_1, \dots, S\_7\rbrace$ participates in exactly $\binom{6}{2} = 15$ meta-configurations of Stratum 0 and remains absent (acting as an unmodeled substrate or external reception perimeter) in the other $\binom{6}{3} = 20$.
2. **Vertical emergence span ($w\_{\mathrm{span}}$).** Independent of any recorded anchor designation, order the seven strata vertically as $S\_1 < S\_2 < \dots < S\_7$ along $P\_7$ and define $w\_{\mathrm{span}}(\lbrace S\_x, S\_y, S\_z\rbrace) := z - x \in \lbrace 2, 3, 4, 5, 6\rbrace$. Across the thirty-five triples, $w\_{\mathrm{span}}$ forms the exact palindrome $5 + 8 + 9 + 8 + 5 = 35$, exposing three sharp facts: zero `S0R1` keystones are contiguous ($w\_{\mathrm{span}} = 2$); all five contiguous triples live exclusively in `S0R2` (three basal) and `S0R3` (two upper); and all five end-to-end triples $\lbrace S\_1, S\_y, S\_7\rbrace$ ($w\_{\mathrm{span}} = 6$) split strictly between epistemically mediated `S0R1` ($S\_y \in \lbrace S\_2, S\_4, S\_5\rbrace$) and unmediated `S0R4` ($S\_y \in \lbrace S\_3, S\_6\rbrace$).

## How $\mathcal{G}\_{\mathrm{meta}}$ separates from $\mathcal{G}\_1$

Stratum 0 carries its own five-node acyclic star DAG, **$\mathcal{G}\_{\mathrm{meta}}$** (distinct from Motter and Lai's initial network graph $\mathcal{G}\_0$ in [Appendix A.6](appendix-a-mathematics.md)), with unique root `S0R1` and four directed inheritance edges (`S0R1` to `S0R2`, `S0R3`, `S0R4`, and `S0R5`). That keeps the thirty-five-node intra-stratum DAG $\mathcal{G}\_1$ (`S1R1` to `S7R5`, $83$ directed edges, rooted uniquely at `S1R1` in [Ch. 56](56-s1-r1-physical-keystones.md)) completely intact and unchanged.

A zero coordinate $k\_a = 0$ in a meta-quotient records only zero local anchor strata on axis $a$ inside that fiber; it never sets a trajectory score $S\_a = 0$ and never acts as a live Stage-2 `Unparsable` verdict, because `S0R1` supplies upstream architectural coverage inside $\mathrm{Cone}\_{\mathrm{meta}}(S\_0 R\_j)$.

## Where each meta-regime is argued

| Meta-Quotient / Chapter | Regime & Fiber | Span `(2, 3, 4, 5, 6)` | End-to-End / Contiguous | Core Cross-Stratum Tension |
| :--- | :--- | :---: | :---: | :--- |
| [S0R1 (Ch. 51)](51-s0-r1-meta-keystones.md) | `R1` Keystone · 12 `(1,1,1)` | `(0, 2, 3, 4, 3)` | `3 / 0` | Full trans-triadic circuits bridging vital, epistemic, and governance strata (`M01`–`M12`) |
| [S0R2 (Ch. 52)](52-s0-r2-meta-governance-exposure.md) | `R2` Gov Exposure · 9 | `(3, 3, 3, 0, 0)` | `0 / 3` | Material, living, and epistemic couplings lacking `S6` and `S7` (`M13`–`M21`) |
| [S0R3 (Ch. 53)](53-s0-r3-meta-vital-exposure.md) | `R3` Vital Exposure · 9 | `(2, 2, 2, 3, 0)` | `0 / 2` | Disembodied formal, archival, clinical, and institutional loops lacking `S1` and `S3` (`M22`–`M30`) |
| [S0R4 (Ch. 54)](54-s0-r4-meta-epistemic-exposure.md) | `R4` Epi Exposure · 4 | `(0, 0, 1, 1, 2)` | `2 / 0` | Direct substrate-institution collisions ($K\_4$ on $\lbrace S\_1, S\_3, S\_6, S\_7\rbrace$) lacking `S2, S4, S5` (`M31`–`M34`) |
| [S0R5 (Ch. 55)](55-s0-r5-meta-pure-epistemic.md) | `R5` Pure Epi · 1 `(3,0,0)` | `(0, 1, 0, 0, 0)` | `0 / 0` | Lone pure-epistemic triad $\lbrace S\_2, S\_4, S\_5\rbrace$ isolated from reality and governance (`M35`) |

## Scope limits of Stratum 0

The thirty-five stratum-triples do not turn cross-stratum dynamics into a cosmic grid or replace the cyclic feedback matrices $M\_{\mathrm{cyc}}$ of [Ch. 101](101-arrows-that-bend-the-strata.md). They provide a finite, falsifiable diagnostic taxonomy: a triple deserves meta-level analysis only when the collapse mechanism is **triadically irreducible**, failing to decompose into three separate pairwise edges between strata. Throughout, the minimum is not a weighted sum, and the co-diagnostic pair $\mathcal{D}\_{\mathrm{diag}} = \bigl(M\_{\mathrm{Leontief}}, \Theta\_{\mathrm{basin}}\bigr)$ remains strictly *ex post* under Reflexive Brake 4.
