# Review Report -- Appendix D Claim Ledger, Source Custody for CL-016 and CL-131

- **Specialist:** `philosophy-sources`
- **Date (UTC/Local):** `2026-12-13 06:45 UTC`
- **Target File(s):** `book-src/appendix-d-claim-ledger.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The revised ledger rows keep every attribution on the claim it can carry. CL-016 records both the unequal-weight Kish effective count and the cluster design-effect reduction $n\_{\mathrm{eff}} = n/\mathrm{DEFF}$ with $\mathrm{DEFF} = 1 + (\bar{m}-1)\rho$, so the clustered-observation claim is owned by Kish (1965) rather than by an unstated design assumption. CL-131 presents $\varepsilon < \gamma/\beta$ as a general sufficient condition and states the linear-quadratic threshold $|\varepsilon| < 1+\lambda$ separately, so Perdomo et al. (2020) is not stretched into a universal non-convergence theorem. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the two corrected rows.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/appendix-d-claim-ledger.md:156`: checked CL-016; the design-effect clause is stated as $n\_{\mathrm{eff}} = n/\mathrm{DEFF}$ with $\mathrm{DEFF} = 1 + (\bar{m}-1)\rho$ for mean cluster size $\bar{m}$ and intracluster correlation $\rho$, and it remains beside the unequal-weight count $n\_{\mathrm{eff}} = \left(\sum\_i w\_i\right)^2/\sum\_i w\_i^2$ while the two formulas stay distinct and each stays with its named owner; the Kish (1965) attribution remains the owner of the design-effect construction.
  - `book-src/appendix-d-claim-ledger.md:271`: checked CL-131; the gamma/beta contraction bound $\varepsilon < \gamma/\beta$ is marked as a general sufficient condition rather than a universal threshold, and the linear-quadratic threshold $|\varepsilon| < 1+\lambda$ is stated separately and attributed to the same Perdomo et al. (2020) warrant, matching what ch48 proves.
  - `python3 .github/checks/structure.py` -> exit `0`.
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
  - `python3 .agents/scripts/check_symbolic_math.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/appendix-d-claim-ledger.md:156`: checked that the cluster formula stays a design-effect definition beside the unequal-weight count, so the parenthetical reads as a definition rather than a new estimator.
  - `book-src/appendix-d-claim-ledger.md:271`: checked that the sufficient condition stays sufficient and that the linear-quadratic threshold is confined to the model it belongs to, so the corrected claim stays within the cited theorem.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
