# Review Report -- Custody Spec-Shrinking Path Gate Fix

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-12 21:15 UTC`
- **Target File(s):** `.agents/scripts/check_custody_provenance.py`, `tools/test_custody_spec_shrinking.py`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

`_has_path_spec_shrinking` decided eligibility by scanning added lines before consulting the path allowlist, so a new tool entry point that defines `main()` was classified as spec shrinking and forced two human signoffs for an ordinary oracle. The commit moves the path test ahead of the content scan: only custody-bearing paths can now be spec shrinking, while the same lines inside `.agents/scripts/` still count. The review was executed by the coordinating agent under the owner's written authorization of 2026-12-12, with no independent reviewer available or participating.

## Findings

No verified defects within this specialist's scope.

## Verification & Counterexamples

- **Commands / Checks Run:**
  - `.agents/scripts/check_custody_provenance.py:499` to `.agents/scripts/check_custody_provenance.py:506`: inspected the reordered gate; `elig` is computed from the path before `_has_spec_shrinking(cl)` runs, and non-eligible paths return `False`.
  - `tools/test_custody_spec_shrinking.py:1-55`: ran `python3 tools/test_custody_spec_shrinking.py -v` -> exit `0` (`3` tests: new tool entry point not shrinking, gate script entry point still shrinking, non-allowlisted path ignored).
  - `python3 .agents/scripts/check_custody_provenance.py --strict-bloat --commits 9` -> the tools oracle row now reads `PASS`.
  - `python3 .github/checks/structure.py` -> exit `0`.
  - `python3 .agents/scripts/check_notation.py` -> exit `0`.
  - `python3 .agents/scripts/check_style_and_citations.py` -> exit `0`.
- **Adversarial Inspection:**
  - `.agents/scripts/check_custody_provenance.py:500`: checked that the allowlist still names every custody-bearing prefix, so the fix narrows the trigger set without weakening any protected surface.
  - `tools/test_custody_spec_shrinking.py:32`: checked that deleting `main()` from an allowlisted gate script still reports spec shrinking, so the regression test cannot pass by disarming the gate.

## Reviewer Independence Disclosure

The review was executed by the coordinating agent under the owner's authorization of 2026-12-12. No independent human reviewer was available; the owner authorized use of his name as the Tier-1 signoff in development mode. This artifact records work by the agent only and credits no other reviewing party.
