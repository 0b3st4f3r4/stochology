# Review Report -- Chapter 49 Moral Luck and Apt Agency, Source Custody

- **Specialist:** `philosophy-sources`
- **Date (UTC/Local):** `2026-12-12 23:40 UTC`
- **Target File(s):** `book-src/49-moral-luck-apt-agency-institutions.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrections keep each empirical and formal source on the claim it supports: Zheng and Meister own the ten-bits-per-second bound, Wong and colleagues own the sepsis alert validation, Gigerenzer and Hoffrage own the integer-frequency presentation, Chouldechova owns the predictive-parity identity, and the National Commission owns the Macondo pressure record. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/49-moral-luck-apt-agency-institutions.md:264`: checked the throughput citation; Zheng and Meister (2025) are cited for the biological conscious throughput figure, and Wong et al. (2021) are cited for the external validation result of low positive predictive value under real prevalence.
  - `book-src/49-moral-luck-apt-agency-institutions.md:266`: checked the Gate 2 bandwidth bound; it inherits the Zheng and Meister citation, while the service-time and utilization formulas are marked as the framework's own model assumptions.
  - `book-src/49-moral-luck-apt-agency-institutions.md:285`: checked the predictive-value passage; the expression and the fixed-ROC comparison are presented as elementary consequences of the definition, with no source credited for the algebra.
  - `book-src/49-moral-luck-apt-agency-institutions.md:295`: checked the fairness paragraph; Chouldechova's identity is cited for the relation between the false-positive rate ratio and the prevalence odds ratio, and the Broward County audit is attributed to Larson, Mattu and coauthors.
  - `book-src/49-moral-luck-apt-agency-institutions.md:336`: checked the Macondo record; the pressure readings and the bladder-effect reference are attributed to the National Commission (2011), and the protocol-underspecification diagnosis is the framework's own reading of the record.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .github/checks/structure.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/49-moral-luck-apt-agency-institutions.md:295`: checked that the identity is not claimed to decide whether a positive prediction imposes a burden or awards a benefit, since that judgement is left outside the algebra.
  - `book-src/49-moral-luck-apt-agency-institutions.md:264`: checked that the ten-bits-per-second figure stays a throughput bound on conscious processing, and that decision quality is treated as a separate matter.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
