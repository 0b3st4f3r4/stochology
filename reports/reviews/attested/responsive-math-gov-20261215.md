# Blind Review — Commit 611bd73b (redteam-gov: Governance Invariants & Harness Boundaries Across Responsive Math)

- **Specialist:** `redteam-gov`
- **Leontief Verdict:** `CLEAN`
- **Target File(s):** `mathjax.js`, `theme/book.css`, `tools/e2e_web.py`, `book-src/01-deciding-without-knowing.md`, `book-src/04-it-worked-so-i-was-right.md`, `book-src/08-three-things-you-cant-trade.md`, `book-src/20-legitimacy-and-institutions.md`, `book-src/41-the-triad-and-the-minimum.md`, `book-src/48-reactive-worlds-performativity-goodhart.md`, `book-src/49-moral-luck-apt-agency-institutions.md`, `book-src/50-methodological-families-reflexivity.md`, `book-src/76-s6-r1-strategic-keystones.md`, `book-src/77-s6-r2-strategic-governance-exposure.md`, `book-src/78-s6-r3-strategic-vital-exposure.md`, `book-src/80-s6-r5-strategic-pure-epistemic.md`, `book-src/83-s7-r3-legal-vital-exposure.md`, `book-src/84-s7-r4-legal-epistemic-exposure.md`, `book-src/92-sealed-bow-and-uncommuted-verdict.md`, `book-src/94-yesterdays-crosswind-in-the-string.md`, `book-src/95-collision-at-ten-bits-per-second.md`, `book-src/96-arrows-that-bend-the-strata.md`, `book-src/97-the-hijacked-kairos-and-exception.md`, `book-src/98-when-the-target-draws-its-bow.md`, `book-src/99-unsealing-the-vault-after-impact.md`

## Audited Central Thesis

Amended commit `611bd73b` changes zero files among the 24 governance-scoped targets relative to `c44086a0` (modifying only `book-src/11-sequences-limits-continuity.md`), preserving all governance invariants, Reflexive Brakes 1-4, non-indemnifiable liability, fail-closed gates, external custody boundaries, anti-Goodhart constraints, and prohibited-apparatus rules across the 21 modified governance and Part V/VII chapters while adding responsive math containment in `mathjax.js` and `theme/book.css` and mobile math checks in `tools/e2e_web.py` without introducing DOM injection, print clipping, accessibility regressions, or test weakening.

## Findings

No verified defects within this specialist's scope.

## Verification & Counterexamples

- **Checks Run:**
  - `git diff c44086a0 611bd73b --stat` -> exit `0` (`only book-src/11-sequences-limits-continuity.md modified; 0 of 24 Target Files changed`)
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass; 454 advisory numeral census candidates, 0 near-duplicates`)
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0` (`PASS across 146 scanned files, 204 DOIs / 94 arXiv checked`)
  - `ruff check tools/e2e_web.py` -> exit `0` (`All checks passed!`)
  - `python3 -m unittest tools/test_platform.py` -> exit `0` (`Ran 59 tests in 7.728s — OK`)
  - `node --test adapters/ts/web_security.test.mjs` -> exit `0` (`28 passed, 0 failed`)
- **Web, Style, and E2E Boundary Audit:**
  - `mathjax.js:476`: `updateMathScrollState`, `bindMathScrollWatcher`, `getHostInnerWidth`, and `enhanceResponsiveMath` (`mathjax.js:476-622`, wired into `finishMathPass` at `mathjax.js:4338-4341` and async passes at `mathjax.js:4460-4462` and `mathjax.js:4607-4611`) perform zero `innerHTML` writes and mutate only static class names (`stoch-math-overflow`, `stoch-math-inline-scroll`), static boolean/ARIA attributes (`data-scroll-left`, `data-scroll-right`, `tabindex="0"`, `role="region"`, `aria-label="Scrollable equation"`), and passive scroll listeners, cleaning up owned attributes when overflow disappears and skipping table math.
  - `theme/book.css:1138-1221`: preserves `:focus-visible` focus rings (`theme/book.css:1138-1144`), bounds mobile display math (`theme/book.css:1054-1067`), keeps inline scroll containment targeted via `.stoch-math-inline-scroll` (`theme/book.css:1206-1221`), unclips overflow and removes scroll-edge shadows under `@media print` (`theme/book.css:3479-3483`), and styles `.stoch-eq-tools` backdrop (`theme/book.css:6361-6362`).
  - `tools/e2e_web.py:1832-1902`: adds mobile responsiveness assertions on Chapter 06 (`merror == 0`, `mathCount > 20`, `scrollWidth <= innerWidth + 2`, `offenders == []`) inside `_tc_mobile_viewport_and_overflow_menu` without weakening any existing assertion.
- **Manuscript Governance Invariant Audit (All 21 Chapters in `611bd73b`):**
  - `book-src/01-deciding-without-knowing.md:191`: multiline display formatting preserves expected cost cancellation and the institutional versus affected-party threshold split (`p*_affected < p*_inst`) at `book-src/01-deciding-without-knowing.md:320`.
  - `book-src/04-it-worked-so-i-was-right.md:201`: multiline display split preserves the survivor-selection odds ratio without altering domain guard `s_l > 0`.
  - `book-src/08-three-things-you-cant-trade.md:159-309`: restructured prose preserves non-overridable hardware interlocks, cross-tier worker refusal rights, owner downside liability (`book-src/08-three-things-you-cant-trade.md:177`), fail-closed missing axes and perimeters (`book-src/08-three-things-you-cant-trade.md:185`, `257`), non-compensatory Leontief minimum proofs (`book-src/08-three-things-you-cant-trade.md:213-218`), Collapse Propositions 1-3 (`226-228`), Reflexive Brakes 1-4 (`240-247`), strictly retrospective `D_diag = (M_Leontief, Theta_basin)` (`251-263`), and verbatim empirical bounds from Haldane & Madouros (2012) and Ostrom (2010) (`291-294`) matching `book-src/appendix-d-claim-ledger.md`.
  - `book-src/20-legitimacy-and-institutions.md:162`: preserves the four non-substitutable binary factors of Bovens accountability (`Observability`, `Authority`, `Consequence`, `AntiClosure`).
  - `book-src/41-the-triad-and-the-minimum.md:174`: preserves the `V_prod(tau)` volume contraction integral; `book-src/41-the-triad-and-the-minimum.md:317` preserves the finite non-self-extending sunset, monotonic cross-reopening cumulative cap, and Regime III-A/B escalation rules.
  - `book-src/48-reactive-worlds-performativity-goodhart.md:142-252`: preserves `REL_CORP`, out-of-fold debiasing under Reflexive Brake 1 (`158-161`), Tian-Pearl counterfactual bounds (`209-216`), and Perdomo `theta_PS` vs `theta_PO` separation under externally pre-registered `lambda` (`240-252`).
  - `book-src/49-moral-luck-apt-agency-institutions.md:136-338`: preserves `O_gov` three-gate minimum (`136-140`), `tau_detect` and `delta*` / `a*_skill` algedonic discounting bounds (`203-206`, `331-338`), and Chouldechova impossibility derivation (`251-263`).
  - `book-src/50-methodological-families-reflexivity.md:252-338`: preserves Reflexive Brake 1 anti-padding rule (`252`) and Falsifiers F1-F5 selection-adjusted severity inequalities (`326-338`).
  - `book-src/76-s6-r1-strategic-keystones.md:33`: spacing cleanup preserves group-wide SPV cap aggregation, Kelly estimation shrinkage, and tail-exposure gates.
  - `book-src/77-s6-r2-strategic-governance-exposure.md:23` and `book-src/77-s6-r2-strategic-governance-exposure.md:41`: preserves cumulative project-perimeter aggregation, parent enterprise veil-piercing, and survival clock throttling.
  - `book-src/78-s6-r3-strategic-vital-exposure.md:45`: spacing cleanup preserves coalition screening and `B^+(f)` caps against Sybil gaming.
  - `book-src/80-s6-r5-strategic-pure-epistemic.md:24`: preserves ATT plus selection-bias decomposition under `SUTVA` framing.
  - `book-src/83-s7-r3-legal-vital-exposure.md:55`: preserves Manski corruption bounds, exclusion of uncalibrated artifacts, state/custodian escrow with defense standing, and external custody seals.
  - `book-src/84-s7-r4-legal-epistemic-exposure.md:27`, `66`, and `80`: preserves common-cause barrier limits (`27-30`), Byzantine topological collusion bounds (`66`), and `T3Archive` out-of-band probes with monotonic exile semilattice (`80`).
  - `book-src/92-sealed-bow-and-uncommuted-verdict.md:125` and `133`: preserves offline ex-post IUT validity and `T1-T3` anti-bias prerequisites.
  - `book-src/94-yesterdays-crosswind-in-the-string.md:31-124`: preserves cross-step state propagation and `Theta_basin,t` clamping (`31-36`), unit-invariant `m_vital,t` minimum (`40-47`), censoring distortion and Manski compression bounds (`87-101`, `111`), and externally anchored `CounterInductiveReopen` solvency checks (`121-124`).
  - `book-src/95-collision-at-ten-bits-per-second.md:37-77`: preserves Compliance DoS queueing ceilings (`37-42`), `Vol_chamfer` lexicographic `B_gov,min` governance floor (`60-71`), and Reflexive Brake 4 separation (`77-79`).
  - `book-src/96-arrows-that-bend-the-strata.md:33-96`: preserves cyclic feedback bounds (`33-36`), step clamping (`46-50`), fold bifurcation separatrix (`78-82`), and uniform worst-case delay budget `B` with Reflexive Brake 3 sunsets (`96-98`).
  - `book-src/97-the-hijacked-kairos-and-exception.md:107-143`: preserves `rho_buf,crit` utilization ceiling (`107-110`) and Brake 3 Invariant 1 external custody mass-balance audit `TTS_survival^adj(t)` (`136-143`).
  - `book-src/98-when-the-target-draws-its-bow.md:105`: preserves cross-archer external reception tolerance `Theta_basin^(B)`.
  - `book-src/99-unsealing-the-vault-after-impact.md:129-138`: preserves externally attested interference matrix bounds `S_a^eff` and `Theta_basin^eff` without adding a fourth axis.
