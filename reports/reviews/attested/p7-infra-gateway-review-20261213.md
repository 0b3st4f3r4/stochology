# Review Report -- Federated Query Gateway and Hub/Catalog UI Consolidation

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-13 13:18 UTC`
- **Target File(s):** `tools/helm/query_gateway.py`, `tools/helm/stochology-stack/files/catalog.html`, `tools/helm/stochology-stack/files/favicon.svg`, `tools/helm/stochology-stack/files/hub.html`, `tools/helm/stochology-stack/files/query_gateway.py`, `tools/helm/stochology-stack/files/ui.css`, `tools/helm/stochology-stack/files/ui.js`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

Extracting static Hub and Data Catalog assets out of `query_gateway.py` preserves strict read-only DuckDB and PostgreSQL SQL guardrails, host-bound CORS checks, and the six-service Hub and OpenAPI surface while removing retired Neo4j, NeoDash, Qdrant, and embedding-server routes cleanly. This artifact records the coordinating agent's post-patch verification under owner authorization.

## Findings

No verified defects within the governance scope of the reviewed gateway and UI assets; none found.

## Verification & Counterexamples

- `tools/helm/query_gateway.py:1`: verified legacy root wrapper removal after moving the gateway module under the chart `files/` directory.
- `tools/helm/stochology-stack/files/query_gateway.py:233`: verified `validate_readonly_sql` enforces read-only SELECT and CTE execution and blocks write queries.
- `tools/helm/stochology-stack/files/query_gateway.py:570`: verified `probe_stack_services` checks the six consolidated services (`postgres`, `query-gateway`, `openclaw`, `grafana`, `loki`, `prometheus`).
- `tools/helm/stochology-stack/files/hub.html:1`: inspected consolidated six-service Hub portal links without retired endpoints.
- `tools/helm/stochology-stack/files/catalog.html:1`: checked Data Catalog SQL playground snippets targeting `lh.graph.*` and `pg.*`.
- `tools/helm/stochology-stack/files/ui.css:1`: inspected extracted Hub and Catalog stylesheet tokens.
- `tools/helm/stochology-stack/files/ui.js:1`: checked shared client SQL query runner and status rendering helpers.
- `tools/helm/stochology-stack/files/favicon.svg:1`: verified vector brand asset matches the consolidated portal HTML references.
- `python3 -m unittest tools/test_platform.py -v` -> exit `0` (`16 passed`).
- `python3 .github/checks/structure.py` -> exit `0` (`all structural gates pass`).

## Reviewer Independence Disclosure

This review was executed by the coordinating agent under the owner's authorization in single-developer mode. No other reviewing party is credited in this artifact.
