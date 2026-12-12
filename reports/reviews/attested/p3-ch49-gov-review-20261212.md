# Review Report -- Chapter 49, Governance Red-Team Pass

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-13 00:06 UTC`
- **Target File(s):** `book-src/49-moral-luck-apt-agency-institutions.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrected passage narrows a governance inference that previously proved too much: an intact key now rules out tampering with the sealed commitment, while attributing a bad outcome to genuine exogenous risk additionally requires the pre-committed distinguishability and aptness tests, so the institution cannot convert a clean vault into a blanket immunity claim. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/49-moral-luck-apt-agency-institutions.md:140`: checked that the three gates and the pre-step evaluation are unchanged, so tamper exclusion remains a necessary condition and is not presented as sufficient for exogenous attribution.
  - `book-src/49-moral-luck-apt-agency-institutions.md:140`: checked that the distinguishability and aptness tests are stated as pre-committed conditions, so they cannot be selected after seeing the outcome and used to excuse a failure.
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/49-moral-luck-apt-agency-institutions.md:140`: checked that "rules out tampering" is limited to after-the-fact tampering with the sealed prior commitment and does not exclude ex-ante gaming of the criteria.
  - `book-src/49-moral-luck-apt-agency-institutions.md:140`: checked that the corrected sentence does not weaken the clawback escrow or clean-closure requirements stated earlier in the paragraph.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
