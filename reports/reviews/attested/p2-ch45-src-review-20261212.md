# Review Report -- Chapter 45 Attribution and Source Custody

- **Specialist:** `philosophy-sources`
- **Date (UTC/Local):** `2026-12-12 22:23 UTC`
- **Target File(s):** `book-src/45-world-to-archive-big-data-paradox.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The chapter 45 corrections keep every attribution inside the claim it can carry: Kish and Moulton remain the owners of the design-effect decomposition, Horvitz and Thompson remain attached to inverse-probability estimation while Hájek remains the ratio estimator, Meng remains the owner of the exact weighted bias identity and the harmonic count, Dwork and colleagues remain attached to differential privacy with composition stated separately, and Squire, Chao, Lum and the bitemporal sources keep their respective archive claims. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the cited passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/45-world-to-archive-big-data-paradox.md:192`: checked that Moulton (1986) is credited with the unequal-cluster-size adjustment and Kish (1965) with the design-effect family, and that the intra-cluster correlation is kept distinct from Meng's selection correlation.
  - `book-src/45-world-to-archive-big-data-paradox.md:202`: checked that Horvitz and Thompson (1952) are attached to inverse-probability weighting and that the Hájek ratio estimator is presented as the normalized alternative, with Meng (2018) owning the bias identity used later.
  - `book-src/45-world-to-archive-big-data-paradox.md:259`: checked that Dwork, McSherry, Nissim and Smith (2006b) remain the owners of the differential-privacy definition and the Laplace sensitivity scaling.
  - `book-src/45-world-to-archive-big-data-paradox.md:265`: checked that the `\delta \ll 1/n` guidance is presented as this work's operational rule, not as a theorem attributed to the cited privacy authors.
  - `book-src/45-world-to-archive-big-data-paradox.md:275`: checked that the attenuation result is described as mirroring the reliability-ratio argument without attributing the derivation to a specific cited author.
  - `book-src/45-world-to-archive-big-data-paradox.md:293`: checked that Squire (1988) is attached to the Literary Digest reading and Meng (2018) to the non-probability panel result, and that the weighted correlation is presented as a notational completion of Meng's identity.
  - `book-src/45-world-to-archive-big-data-paradox.md:317`: checked that Manski (1990, 2003) remain the owners of the bounded-support envelope and that no new citation was introduced by the revision.
  - `book-src/45-world-to-archive-big-data-paradox.md:325`: checked that the inverse-probability premise is attributed to Horvitz-Thompson and the correlation-bound sensitivity count to Meng's operational archive setting.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
  - `python3 .agents/scripts/check_notation.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/45-world-to-archive-big-data-paradox.md:192`: checked that the text does not attribute the exact additive composition to Moulton, since the composition is stated for the large-`C` limit of this work.
  - `book-src/45-world-to-archive-big-data-paradox.md:265`: checked that no privacy source is made responsible for the cumulative-composition clause beyond what the cited differential-privacy literature supports.
  - `book-src/45-world-to-archive-big-data-paradox.md:317`: checked that the piecewise envelope is not presented as a new result but as inversion of the cited Manski bounds.
  - `book-src/45-world-to-archive-big-data-paradox.md:338`: checked that the Bridge keeps the five deliverables tied to their stated sources and adds no citation.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
