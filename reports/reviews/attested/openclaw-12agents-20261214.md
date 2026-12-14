# Attested OpenClaw 12-Agent Tri-Tier Cognitive Brain (`system-1` + Paraconsistent Core + `system-2`)

- **Date:** `2026-12-14 10:34 -03` (`13:34 UTC`)
- **Tooling Commit:** `14c50f56` (`feat(openclaw): add system-1 and system-2 poles for 12-agent tri-tier cognitive brain`, `Custody-Tier: tier1-invariant-core`)
- **Files Covered (`8`):** `tools/openclaw/bootstrap.py`, `tools/openclaw/EGM.md`, `tools/openclaw/templates/openclaw.template.json`, `tools/openclaw/templates/shared-guidance/stochology-contract.md.tmpl`, `tools/openclaw/templates/workspaces/main/AGENTS.md.tmpl`, `tools/openclaw/templates/workspaces/system-1/AGENTS.md.tmpl`, `tools/openclaw/templates/workspaces/system-2/AGENTS.md.tmpl`, `tools/test_platform.py`

## Leontief Consolidated Verdict: `CLEAN`

| Oracle / Gate | Runner / Session | Model / Node | Verdict | Verified Evidence |
| :--- | :--- | :--- | :--- | :--- |
| Bootstrap (`bootstrap.py`) | Host `python3` | `Nitro-ANV15-41` | `PASS` | `14` rendered files (`stochology-contract.md`, `policy.jsonc`, `12` `AGENTS.md`), `0` unresolved placeholders, `openclaw.json` merged |
| Platform & Lint Suite | `ruff check tools/`, `test_platform.py`, `check_egm_drift.py` | Host (`python3` 3.13.7) | `PASS` | `ruff` clean (`All checks passed!`); `59` platform tests `OK` (`7.358s`); `44` `EGM.md`, `2898` `[file:symbol]` refs, `0` drift |
| Smoke Test (`system-1`) | `smoke-system1-20261214` | `google/gemini-4-hydrogen` (`low`) | `PASS` | `5.08s`, `$0.00`, `fallbackUsed: false`; confirmed read-only `edit`/`apply_patch` denied, 4 Type 1 duties (Evans & Stanovich / Kahneman & Klein / De Neys), and mediation handoff |
| Smoke Test (`system-2`) | `smoke-system2-v2-20261214` | `openai/gpt-6.2-sol` (`high`) | `PASS` | `7.91s`, `$0.0261`, `fallbackUsed: false`; confirmed read-only `edit`/`apply_patch` denied, 4 Type 2 duties (decoupling / Algorithmic+Reflective / Mercier & Sperber / `S1_vs_S2` tension packet), and mediation handoff |
| `ci-custody` (blind) | `openclaw-12agents-20261214-ci` | `google/gemini-4-hydrogen` (`Nitro-ANV15-41`) | `CLEAN` | Verified `ruff`, `59` tests (`8.371s`), `check_egm_drift.py` (`0` drift), `check_custody_provenance.py` (`Bloat Alert: False`, `Protected: 0`), and all 12 agents across `entries`, `agent-guidance`, and `knowledge` |
