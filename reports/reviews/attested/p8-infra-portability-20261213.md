# Review Report -- Linux/macOS Portability, OpenClaw Templates, and Environment Doctor

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-13 14:38 UTC`
- **Target File(s):** `tools/doctor.py`, `tools/helm/README.md`, `tools/helm/deploy.sh`, `tools/helm/stochology-stack/templates/openclaw.yaml`, `tools/helm/stochology-stack/values.yaml`, `tools/helm/stochology-stack/values-macos.yaml`, `tools/openclaw/bootstrap.py`, `tools/openclaw/templates/openclaw.template.json`, `tools/openclaw/templates/policy.jsonc`, `tools/openclaw/templates/shared-guidance/stochology-contract.md.tmpl`, `tools/openclaw/templates/workspaces/ci-custody/AGENTS.md.tmpl`, `tools/openclaw/templates/workspaces/formal-auditor/AGENTS.md.tmpl`, `tools/openclaw/templates/workspaces/lean-formal/AGENTS.md.tmpl`, `tools/openclaw/templates/workspaces/main/AGENTS.md.tmpl`, `tools/openclaw/templates/workspaces/manuscript-editor/AGENTS.md.tmpl`, `tools/openclaw/templates/workspaces/redteam-auditor/AGENTS.md.tmpl`, `tools/openclaw/templates/workspaces/rust-core/AGENTS.md.tmpl`, `tools/test_platform.py`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

Replacing hardcoded local home paths and machine-specific node identifiers across `tools/helm/` and versioning secret-free OpenClaw templates with `tools/openclaw/bootstrap.py` and `tools/doctor.py` enables repeatable Linux and macOS operation without storing credentials in Git, relaxing `policy.jsonc`, or requiring the optional external review directory. This artifact records the coordinating agent's post-patch verification under owner authorization.

## Findings

No verified defects within the governance and platform-portability scope of the reviewed files; none found.

## Verification & Counterexamples

- `tools/openclaw/bootstrap.py:1`: verified non-destructive deep merge preserves `gateway`, `models`, `auth`, and extra user fields while keeping `plugins.allow` unset and rejecting unresolved `{{...}}` placeholders.
- `tools/openclaw/templates/openclaw.template.json:1`: verified all 7 Stochology agents, `policy.jsonc`, and `AGENTS.md.tmpl` contain zero hardcoded usernames, tokens, or pinned machine node IDs.
- `tools/helm/stochology-stack/values.yaml:1`: verified neutral default host paths are populated dynamically at deploy time.
- `tools/helm/stochology-stack/values-macos.yaml:1`: verified macOS Kubernetes overlay disables Linux-only `openclaw` and `nodeExporter` pods while preserving loopback-bound data and observability services.
- `tools/helm/stochology-stack/templates/openclaw.yaml:62`: verified `stochology-review` env var and hostPath mount are guarded by `openclaw.mountStochologyReview`.
- `tools/helm/deploy.sh:1`: verified OS (`Linux`/`Darwin`), UID/GID, dynamic `hostPaths.*`, `open_url()` on macOS, `lsof` fallback, `bootstrap` subcommand, and `values-macos.yaml` lint parity.
- `tools/doctor.py:1`: verified stdlib cross-platform toolchain checker (`required`/`recommended`/`optional`) against pinned `formal/lean/lean-toolchain`.
- `tools/helm/README.md:31`: verified Linux and macOS quickstart instructions and neutral data-root defaults.
- `tools/openclaw/templates/policy.jsonc:1`: verified loopback gateway exposure, provider allowlist, and coding tool profile.
- `tools/openclaw/templates/shared-guidance/stochology-contract.md.tmpl:1`: verified parameterized shared contract covering T1-T7 guard sites and 3-family routing.
- `tools/openclaw/templates/workspaces/main/AGENTS.md.tmpl:1`: verified coordinator template parameterizes repository root and host node identifiers.
- `tools/openclaw/templates/workspaces/rust-core/AGENTS.md.tmpl:1`: verified Rust Pure-TCB specialist template preserves no_std and T1/T2/T4 invariants.
- `tools/openclaw/templates/workspaces/lean-formal/AGENTS.md.tmpl:1`: verified Lean 4 specialist template preserves zero-sorry and T1/T2/T4 invariants.
- `tools/openclaw/templates/workspaces/manuscript-editor/AGENTS.md.tmpl:1`: verified manuscript editor template preserves §III/§IV and T1/T2/T3/T7 invariants.
- `tools/openclaw/templates/workspaces/formal-auditor/AGENTS.md.tmpl:1`: verified formal blind-oracle template preserves edit/apply_patch denial and T2/T4/T6 invariants.
- `tools/openclaw/templates/workspaces/redteam-auditor/AGENTS.md.tmpl:1`: verified red-team blind-oracle template preserves web verification, T3 concision, and T1/T2/T3/T6 invariants.
- `tools/openclaw/templates/workspaces/ci-custody/AGENTS.md.tmpl:1`: verified CI custody template preserves Layer-0 gates and T1/T3/T5/T7 invariants.
- `tools/test_platform.py:451`: verified `TestPortabilityGuardrails` enforces zero hardcoded `/home/`, `/Users/`, or machine IDs under `tools/` and tests macOS bootstrap preservation in an isolated temporary directory.
- `python3 -B tools/doctor.py` -> exit `0` (`Linux / x86_64`, all checks `OK`).
- `python3 -B tools/openclaw/bootstrap.py --dry-run` -> exit `0` (`unresolved_placeholders: []`).
- `python3 -B -m unittest tools/test_platform.py -v` -> exit `0` (`27 passed`).
- `KUBECONFIG=$HOME/.kube/config tools/helm/deploy.sh lint` -> exit `0` (`hostPath + pvc + macOS`).
- `tools/helm/deploy.sh up` -> exit `0` (`9/9` pods Running, gateway and hub healthy, `openclaw policy check` passed `68/68`).
- `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).

## Reviewer Independence Disclosure

This review was executed by the coordinating agent under the owner's authorization in single-developer mode. No other reviewing party is credited in this artifact.
