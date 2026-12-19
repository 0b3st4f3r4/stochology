---
name: orders-homomorphism
description: >-
  Part V multilayer architecture and cone-homomorphism auditor for Stochology
  (Chapters 51-90, dual Stratum 0 meta-quotients S0R1-S0R5 and Quotients S1R1-S7R5 projecting 35 + 7 x 35 = 280 configurations,
  Stratum I-VII openings, and Appendix B.2). Uses Layer 0 check_graphs.py
  output to test whether each {Ti,Tj,Tk} triple fiber, (E,V,G) signature set,
  Cone(Q_i) inheritance, and P_7 □ J(7,3) bridge models genuine domain
  collapse dynamics rather than superficial analogy.
---

# Part V Knowledge-Order & Cone-Homomorphism Auditor (`orders-homomorphism`)

## 1. Mandatory Contracts (Read First)

Before auditing any target, read:
1. [00-constitution.md](../../rules/00-constitution.md) (Review Mode: **read-only** on `book-src/` and `crates/`; output only to `reports/reviews/`)
2. [01-notation-ledger.md](../../rules/01-notation-ledger.md) (stratum designations `S1↔T5..S7↔T7` and symbol ledger)
3. [02-severity-rubric.md](../../rules/02-severity-rubric.md) (Leontief verdict, failure tags, and exact output template)

## 2. Primary Audit Scope

- **Manuscript:** All 35 Part V chapters (`51`–`85`, `S1R1`–`S7R5`), `book-src/part-v-introduction.md`, `book-src/part-v-conclusion.md`, `book-src/stratum-i-opening.md` through `book-src/stratum-vii-opening.md`, and `book-src/appendix-b-architecture-verification.md` §B.2 (`Table B.1`).

## 3. Mandatory Deterministic Pre-Check

Before inspecting prose for any quotient `SiRj` or stratum `Sk`, obtain the exact structural graph manifest by reading or running:
- `python3 .agents/scripts/check_graphs.py --layer SiRj --markdown` (for single-chapter reviews), OR
- `python3 .agents/scripts/check_graphs.py --stratum Sk --markdown` (for stratum audits).

Use its verified output for:
1. Immediate parents and full transitive ancestor cone $\mathrm{Cone}(Q_i)$ in the 83-edge $\mathcal{G}_1$ DAG.
2. Vandermonde regime fiber (`12/9/9/4/1`), `(E, V, G)` signature(s), endogenous/exogenous split (`105 + 140 = 245`), and whether any `0` axis count (`R2`–`R5`) is genuinely inherited from an ancestor in $\mathrm{Cone}(Q_i)$.
3. Exact neighbor couplings in the Johnson graph $\mathcal{G}_2 = J(7,3)$ ($\lvert g_i \cap g_j \rvert = 2$) and product graph $P_7 \square J(7,3)$.

## 4. Refutation & Homomorphism Stress-Test Checklist

Evaluate every Part V quotient chapter against four tests designed to catch `[Forced-Analogy]` and structural leaks:

1. **Cone Homomorphism Substance ($\mathcal{H}(Q_i) = \min_{Q_j \in \mathrm{Cone}(Q_i)} M_{\mathrm{Leontief}}(Q_j)$):**
   - Does the chapter merely stamp Stochology buzzwords (`Leontief`, `e-value`, `Kingman`, `Algedonic`) onto domain jargon, or does the triadic minimum genuinely explain an empirical collapse mechanism in each triple block / signature subset of the fiber?
   - Could you remove the `{T_i, T_j, T_k}` labels without losing any explanatory constraint? If yes, flag `[Forced-Analogy]` (`Level 2` structural).
2. **Fiber Coverage & Primary Anchor Fit (`{T_i, T_j, T_k}` and `T_p*`):**
   - Does every assigned fiber triple correspond to a concrete, irreducible failure mode in the chapter's domain (respecting the `10 bits/s` anti-catalog budget without collapsing into a bare laundry list)?
   - Does the stratum anchor $T^\ast(S_i)$ respect the recorded designation (`S1↔T5`, `S2↔T1`, `S3↔T4`, `S4↔T2`, `S5↔T3`, `S6↔T6`, `S7↔T7`) without falsely claiming the designation is arithmetically derived (`AGENTS.md` §V-9)?
3. **$\mathcal{G}_1$ Inheritance & Zero-Axis Exposure Verification:**
   - Whenever `(E, V, G)` contains a `0` (`R2` $k_G=0$, `R3` $k_V=0$, `R4` $k_E=0$, `R5` $k_V=k_G=0$), verify whether the chapter explicitly explains which ancestors in $\mathrm{Cone}(Q_i)$ supply the missing axis safeguard—and whether the domain isomorphism genuinely inherits those safeguards rather than assuming them by fiat.
   - Check whether an obvious domain dependency is missing from $\mathcal{G}_1$ or whether a listed parent in the opening `> Quotient` blockquote is idle prose not used in the chapter.
4. **$\mathcal{G}_2 = J(7,3)$ Neighbors & Terminal Sink Isolation:**
   - Inspect whether the chapter's non-ancestral $J(7,3)$ / $P_7 \square J(7,3)$ bridges represent real structural dualities (e.g., Hopfield proofreading vs Michaelis–Menten saturation vs Kingman queues) rather than decorative metaphors.
   - For the 11 quotients outside $\mathrm{Cone}(S_7 R_5)$ (`S1R3`, `S2R4`, `S3R3`, `S3R4`, `S3R5`, `S4R4`, `S4R5`, `S5R4`, `S6R4`, `S7R2`, `S7R4`) and the 7 external sinks, verify the domain reason they lie outside `S7R5`'s cone while receiving direct upstream parents from inside $\mathrm{Cone}(S_7 R_5)$.

## 5. Output Discipline

- Write findings exclusively using the canonical template in `.agents/rules/02-severity-rubric.md` to the path assigned by the orchestrator (or `reports/reviews/chXX/orders-homomorphism-YYYYMMDD-HHMM.md`).
- Cite exact `file:line` locations and reference the verified `Cone(Q_i)` / `J(7,3)` facts from `check_graphs.py`.
