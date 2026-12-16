# Blind Review — OpenClaw Stochology Membrane Governance, Templates, and WASM Gates

- **Specialist:** `redteam-gov`
- **Leontief Verdict:** `CLEAN`
- **Target File(s):** `.github/checks/gates.toml`, `tools/openclaw/EGM.md`, `tools/openclaw/bootstrap.py`, `tools/openclaw/membrane/index.ts`, `tools/openclaw/membrane/membrane.test.ts`, `tools/openclaw/membrane/openclaw.plugin.json`, `tools/openclaw/membrane/package.json`, `tools/openclaw/membrane/types.ts`, `tools/openclaw/membrane/uds_client.ts`, `tools/openclaw/templates/openclaw.template.json`, `tools/openclaw/templates/policy.jsonc`

## Audited Central Thesis

Commit `6a618f8a` updates `.github/checks/gates.toml` for the 7-export ABI v2 contract and adds the fail-closed OpenClaw `stochology-membrane` plugin, JSON-RPC UDS client (`decodeRegime` and `effectiveFde` decoding), 10-bits/s throttle, blind-oracle mutation blocks (`before_tool_call` and `before_sessions_spawn` over `edit`/`apply_patch`/`write`), ex-post leakage checks, extended `policy.jsonc` / `openclaw.template.json`, and `0o700` `run/` bootstrap handling without hardcoding local home paths or `plugins.allow`.

## Findings

No verified defects within this specialist's scope.

## Verification

- `node --test tools/openclaw/membrane/membrane.test.ts` — exited `0`; `2/2` passed (`E2E-1..E2E-4` fail-closed policy/throttle checks and live `E2E-5` WASM ABI v2 preflight + Rust `stoch-membrane-daemon` over `0600` UDS including oracle, ex-post snake_case, and vital preemption regressions).
- `python3 -m unittest discover -s tools -p "test_*.py"` — exited `0`; `92/92` tests passed in `20.458s`.
- `ruff check tools/` — exited `0`; `All checks passed!`.
- `python3 tools/openclaw/bootstrap.py --dry-run --no-detect-node` and `python3 tools/helm/configure_openclaw.py --check` — both exited `0` with zero unresolved placeholders.
- `python3 .github/checks/security_audit.py` and `python3 .github/checks/structure.py` and `python3 .github/checks/wasm_gates.py` — exited `0`; all Rust dependency audit, structural, and decided WASM gates passed (`0` failed).
- **Inspected Anchors:**
  - `.github/checks/gates.toml:1`, `tools/openclaw/EGM.md:1`, `tools/openclaw/bootstrap.py:1`
  - `tools/openclaw/templates/openclaw.template.json:1`, `tools/openclaw/templates/policy.jsonc:1`
  - `tools/openclaw/membrane/openclaw.plugin.json:1`, `tools/openclaw/membrane/package.json:1`, `tools/openclaw/membrane/types.ts:1`
  - `tools/openclaw/membrane/uds_client.ts:104`, `tools/openclaw/membrane/index.ts:89`, `tools/openclaw/membrane/membrane.test.ts:176`
