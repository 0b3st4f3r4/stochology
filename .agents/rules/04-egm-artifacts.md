---
trigger: always_on
---

# EGM Artifacts & Reports Directory

EGM artifact directory: reports/egm

- Save all generated EGM artifacts and reports (briefs, design drafts, review reports, and `{YYYY-MM-DD}_DRIFT_REPORT.md` drift reports from `/egm-brainstorm`, `/egm-draft`, `/egm-review`, `/egm-review-loop`, `/egm-resolve`, and `/egm-drift-report`) under `reports/egm/` by default instead of the repository root; `reports/egm/` is local-only and gitignored (never committed to remote).
- Keep directory-level package contracts (`EGM.md`) in their respective codebase directories (`crates/`, `formal/`, `adapters/`, `consumers/`, `tools/`, `theme/pwa/`, and root `EGM.md`), and do not write EGM artifacts into `book-src/`, `README.md`, or `AGENTS.md`.
