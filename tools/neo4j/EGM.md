# Neo4j Knowledge Graph & NeoDash Export (`tools/neo4j`)

## Overview

Dual Atlas knowledge-graph exporter (`export_neo4j.py`), Docker/Cypher lifecycle wrapper (`neo4j.sh`), NeoDash v2.4 dashboard definition (`neodash-dashboard.json`), and Cypher query library (`queries.cypher`) projecting the Stochology corpus, `G1` causal cones, `J(7,3)` lateral bridges, Leontief `(E, V, G)` floors, provenance ledger, and theorem traceability into Neo4j 5+.

## Interface

- `export_neo4j.py`:
  - Constants: `CHUNK_SIZE` (`100`), `DASHBOARD_JSON` (`neodash-dashboard.json`), `_ATLAS_CONSTRAINTS`, `_FULL_CONSTRAINTS`, `_CSV_SPECS` (`[export_neo4j.py:CHUNK_SIZE]`, `[export_neo4j.py:DASHBOARD_JSON]`, `[export_neo4j.py:_ATLAS_CONSTRAINTS]`, `[export_neo4j.py:_FULL_CONSTRAINTS]`, `[export_neo4j.py:_CSV_SPECS]`).
  - Helpers: `_cypher_lit`, `_chunks`, `_write_csv`, `_load_dashboard`, `_collect_data`, `_emit_unwind`, `_constraint_stmts`, `_build_seed_cypher`, `_write_all_csvs` (`[export_neo4j.py:_cypher_lit]`, `[export_neo4j.py:_collect_data]`, `[export_neo4j.py:_build_seed_cypher]`, `[export_neo4j.py:_write_all_csvs]`).
  - CLI entrypoint `main` with flags `--out-dir` (default `target/neo4j`), `--atlas-only`, and `--no-dashboard` (`[export_neo4j.py:main]`).
  - Graph node labels: `:Order`, `:Stratum`, `:GuardSite`, `:EntryDoor`, `:Chapter`, `:Source`, `:Claim`, `:Symbol`, `:Theorem`, `:_Neodash_Dashboard`; relationships: `:IN_STRATUM`, `:ARGUED_IN`, `:GUARDS`, `:FEEDS`, `:J73_COUPLES`, `:INCLUDES`, `:LAMINAR_CH`, `:SUPERPOSED_CH`, `:CITES`, `:VERIFIES` (`[export_neo4j.py:_build_seed_cypher]`).
- `neo4j.sh`:
  - CLI subcommands (`usage`): `up [--atlas-only]`, `seed [--atlas-only] [--no-dashboard]`, `down`, `reset`, `status`, `logs [neo4j|neodash]`, `shell [file.cypher]`, `help|-h|--help` (`[neo4j.sh:usage]`).
  - Environment overrides: `NEO4J_CONTAINER`, `NEODASH_CONTAINER`, `NEO4J_IMAGE`, `NEODASH_IMAGE`, `NEO4J_HTTP_PORT`, `NEO4J_BOLT_PORT`, `NEODASH_PORT`, `NEO4J_USER`, `NEO4J_PASSWORD`, `DATA_ROOT`, `AUTO_SEED`, `NEODASH_STANDALONE`, `NEODASH_PATCH_PAGESIZE`, `NEODASH_DASHBOARD_NAME` (`[neo4j.sh:NEO4J_CONTAINER]`).
  - Shell functions: `wait_for_neo4j`, `patch_neodash_pagesize`, `cmd_up`, `cmd_seed`, `cmd_down`, `cmd_reset`, `cmd_status`, `cmd_logs`, `cmd_shell` (`[neo4j.sh:wait_for_neo4j]`, `[neo4j.sh:patch_neodash_pagesize]`, `[neo4j.sh:cmd_up]`, `[neo4j.sh:cmd_seed]`).
- `queries.cypher` & `neodash-dashboard.json`:
  - Cypher query sections `A1`–`A4` (topological invariants), `B1`–`B3` (causal cone and shortest path using `$orderId`, `$fromId`, `$toId`), `C1`–`C2` (lateral cross-cone bridges), `D1`–`D2` (Leontief floor), `E1`–`E2` (guard sites), `F1`–`F4` (provenance/symbols/theorems), and commented `G1` GDS queries (`[queries.cypher:A1]`, `[queries.cypher:$orderId]`, `[queries.cypher:D1]`).
  - NeoDash dashboard `stochology-dual-atlas-v1` defining `neodash_order_id`/`neodash_order_id_display` (default `S7R5`), page `Overview & Invariants` (8 cards `10000000-0000-4000-8000-000000000101`..`108`), and page `Dual Atlas (G1 & J(7,3))` (`[neodash-dashboard.json:uuid]`).

## Invariants

- `_cypher_lit` requires map keys to be strings matching `_IDENT_RE` (`^[A-Za-z_][A-Za-z0-9_]*$`), serializes `NaN`/`Inf` floats to `null`, and raises `TypeError` on unsupported types (`[export_neo4j.py:_cypher_lit]`).
- Uniqueness constraints (`CREATE CONSTRAINT ... IF NOT EXISTS ... IS UNIQUE`) protect `Order.id`, `Stratum.id`, `GuardSite.id`, `EntryDoor.id`, `Chapter.num`, plus `Source.id`, `Claim.id`, `Symbol.id`, `Theorem.id` in full mode and `_Neodash_Dashboard.uuid` when dashboard seeding is enabled (`[export_neo4j.py:_ATLAS_CONSTRAINTS]`, `[export_neo4j.py:_FULL_CONSTRAINTS]`).
- `_build_seed_cypher` emits idempotent `MERGE` statements in `CHUNK_SIZE = 100` `UNWIND` batches, sets `Order.sigMin = min(o["sig"])`, and marks `GUARDS.primary` as `tid == o["primary"]` (`[export_neo4j.py:_build_seed_cypher]`).
- Non-compensatory Leontief rules prohibit weighted sums or averages of `(E, V, G)`; `queries.cypher` and dashboard checks enforce `sigMin = min(sigE, sigV, sigG)` (`[queries.cypher:D1]`).
- Topological audit queries verify 35 `:Order` nodes (`C(7,3)`), 83 `[:FEEDS]` `G1` DAG edges, 79 `[:J73_COUPLES]` edges, 12-regularity of `J(7,3)`, `G1` acyclicity (`[:FEEDS*1..35]`), and 21 `:GuardSite` pairs each co-occurring in 5 `:Order` nodes (`[queries.cypher:A1]`, `[neodash-dashboard.json:10000000-0000-4000-8000-000000000108]`).
- `neo4j.sh` enforces `set -euo pipefail`, binds container ports exclusively to `127.0.0.1`, validates `DATA_ROOT` via `assert_safe_data_root "$DATA_ROOT" "$REPO_ROOT"` in `cmd_reset`, and requires `wait_for_neo4j` (`cypher-shell "RETURN 1;"` within 60 attempts) before seeding (`[neo4j.sh:cmd_reset]`, `[neo4j.sh:wait_for_neo4j]`).
- `patch_neodash_pagesize` patches `bundle.js` only if the replacement is absent and the target snippet occurs `cnt == 1` times (`[neo4j.sh:patch_neodash_pagesize]`).

## Side Effects

- `export_neo4j.py` creates `out_dir` (default `target/neo4j`), writes `seed.cypher` and `out_dir/csv/` (11 atlas CSVs plus 6 provenance/Lean CSVs unless `--atlas-only`), and prints a summary to stdout (`[export_neo4j.py:main]`).
- `neo4j.sh` (`cmd_up`, `cmd_seed`, `cmd_down`, `cmd_reset`, `cmd_shell`) creates `$DATA_ROOT/data` and `$DATA_ROOT/logs`, manages Docker containers (`NEO4J_CONTAINER`, `NEODASH_CONTAINER`), executes `export_neo4j.py` and `cypher-shell --fail-fast`, optionally patches `bundle.js` inside `NEODASH_CONTAINER` via a temporary file (`mktemp`), and recursively deletes `$DATA_ROOT/data` and `$DATA_ROOT/logs` on `reset` (`[neo4j.sh:cmd_up]`, `[neo4j.sh:cmd_seed]`, `[neo4j.sh:cmd_reset]`, `[neo4j.sh:patch_neodash_pagesize]`).

## Verification

- Run: `ruff check tools/`
- Run: `python3 -m coverage run -m unittest discover -s tools -p "test_*.py" && python3 -m coverage report`
