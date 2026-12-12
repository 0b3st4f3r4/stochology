# Review Report -- Wave P1 Governance Surface of the Chapter 20, 40 and 49 Revisions

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-12 21:55 UTC`
- **Target File(s):** `book-src/20-legitimacy-and-institutions.md`, `book-src/40-institution-incentive-metric.md`, `book-src/49-moral-luck-apt-agency-institutions.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

The Wave P1 governance edits in chapters 20, 40 and 49 narrow the claimed reach of institutional devices instead of widening it: rule disclosure is split from sovereign community data, the survival clock is made strict, the emergency triage rule is precommitted, the hazard relay is scoped to imminent danger, the audit boundary excludes FPIC-protected knowledge, and the commitment seal now binds a single authoritative episode. Each edit preserves the obligations already published in the manuscript and no protected gate, trailer rule or signoff condition is relaxed by this wave. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `book-src/20-legitimacy-and-institutions.md:150`: inspected the constitutional-rank paragraph; unmonitored or costlessly revocable rules stay inside the game while an overarching floor or monitored polycentric commitment carries full tail risk, and the sentence no longer collapses the two ranks together.
  - `book-src/20-legitimacy-and-institutions.md:179`: inspected the disclosure clause; affected communities receive decision rules and risk-imposer hazard telemetry, and sovereign CARE/FPIC data from other groups is verified by privacy-preserving or fiduciary attestation rather than compelled disclosure.
  - `book-src/20-legitimacy-and-institutions.md:183`: inspected the conjunctive-veto paragraph; the remedy is labelled as this framework's normative constitutional choice, the premise tallies are retained, and Black's trilemma is no longer claimed to be dissolved.
  - `book-src/20-legitimacy-and-institutions.md:201`: inspected the federal pre-termination warning records; escrow access now verifies disclosures during contested episodes without exposing reporter identities to prospective principals.
  - `book-src/20-legitimacy-and-institutions.md:211`: inspected the two survival regimes; the buffered regime requires survival time to strictly exceed recovery time and the exhausted-slack limit has recovery time meet or exceed survival time, so the boundary is closed at equality.
  - `book-src/20-legitimacy-and-institutions.md:225`: inspected the emergency clause; the pre-declared barrier now carries a precommitted triage rule that bars redirecting certain irreversible harm onto non-consenting members.
  - `book-src/40-institution-incentive-metric.md:151`: inspected the replicator model; the payoffs are normalized per audit period and the notation records that q_eff, c and 1/T share consistent per-period dimensions.
  - `book-src/40-institution-incentive-metric.md:176`: inspected the escalation-channel paragraph; non-imminent reports route off-shift, while imminent hazards reach a protected external or union relay that can reach the independent halt authority during active shifts.
  - `book-src/40-institution-incentive-metric.md:184`: inspected the discursive-dilemma paragraph; the conjunctive veto now requires direct conclusion-level approval over the joint proposal and lethal-omission crises escalate with precedence over deliberation.
  - `book-src/40-institution-incentive-metric.md:190`: inspected the lineage-branching boundary; external basin audits are scoped to biophysical spillover and liability verification and exclude extraction of FPIC-protected community knowledge.
  - `book-src/40-institution-incentive-metric.md:194`: inspected the queueing paragraph; high renewal arrival variance is named separately from serially correlated bursts and peak caps now hold priority admission for survival-critical alerts.
  - `book-src/49-moral-luck-apt-agency-institutions.md:163`: inspected the Gate 3 commitment; external witness custody now anchors at or before dispatch time and binds a single authoritative commitment per episode identifier in an external witness log.
  - `book-src/49-moral-luck-apt-agency-institutions.md:165`: inspected the moral-luck boundary; non-punitive protection reaches genuine outside shocks and upstream defects with frontline blame evaluated apart from upstream failures, and intentional premise rigging is distinguished from negligent framing error.
  - `book-src/49-moral-luck-apt-agency-institutions.md:201`: inspected the sentinel and alert tracks; mixture e-processes and the queue-scaled e-CUSUM carry the active stream index, and good-faith lone refusals receive anti-retaliation protection pending rapid independent inspection.
  - `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).
  - `python3 .agents/scripts/check_notation.py` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
  - `python3 .agents/scripts/check_custody_provenance.py --strict-bloat --commits 12` -> exit `0` with the eight Wave P1 commits PASS.
- **Adversarial Inspection:**
  - `book-src/20-legitimacy-and-institutions.md:179`: checked that disclosure of decision rules is not read as compelled disclosure of sovereign data, since the two data classes are separated in the same clause.
  - `book-src/20-legitimacy-and-institutions.md:211`: checked the equality boundary against the plain-language gloss; strict buffered survival and at-or-before ruin in the exhausted-slack limit are consistent.
  - `book-src/40-institution-incentive-metric.md:176`: checked that the imminent relay does not displace the off-shift routing for ordinary reports and that both paths retain the statutory nullification of gags.
  - `book-src/49-moral-luck-apt-agency-institutions.md:163`: checked that the single-opening property and the single-witness-log binding are compatible with external timestamp anchoring and do not reintroduce a key-holder equivocation window.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
