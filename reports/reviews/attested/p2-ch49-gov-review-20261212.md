# Review Report -- Chapter 49 Moral Luck and Apt Agency, Governance Pass

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-12 23:38 UTC`
- **Target File(s):** `book-src/49-moral-luck-apt-agency-institutions.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The corrections separate what an oversight institution can bind from what it merely hopes for, and each passage names the condition under which authority is exercised. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope; none found in the corrected passages.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/49-moral-luck-apt-agency-institutions.md:264`: inspected the throughput paragraph; the ten-bits-per-second figure is presented as a measured biological limit and joined to the sepsis alert validation, so the arithmetic burden is grounded in an observed alert stream.
  - `book-src/49-moral-luck-apt-agency-institutions.md:266`: inspected the Gate 2 model; the reviewer is a finite-rate server whose conscious bandwidth is distinct from raw display counts, and the cognitive utilization ratio is separated from physical queue utilization.
  - `book-src/49-moral-luck-apt-agency-institutions.md:293`: inspected the instrumentation boundary; a custody archive supports retrospective fairness and partial-identification audits, while direct tests of Gates 2 and 3 require timestamped real-time alarm interrupts and sealed ex-ante commitments.
  - `book-src/49-moral-luck-apt-agency-institutions.md:340`: inspected the domain boundary; protocol underspecification and statistical non-identifiability are named as separate limits on vault sealing, alongside key equivocation and pre-seal framing bias, and the seal is credited only with the authority those conditions allow.
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py --markdown` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `book-src/49-moral-luck-apt-agency-institutions.md:276`: checked that the sentinel and e-process carve-outs are written as strict exceptions, so a pre-authorized physical alarm passes through the throttle to the independent halt authority.
  - `book-src/49-moral-luck-apt-agency-institutions.md:293`: checked that the archive supports retrospective audit only, and that the added instrumentation is stated as a requirement for gate testing.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
