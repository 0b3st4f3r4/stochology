# Stochology Neo4j Graph & Dashboard Tooling

Read-only downstream Neo4j export, lifecycle wrapper, Cypher query catalog, and NeoDash dashboard derived deterministically from `book-src/` via `tools/build_web_assets.py`. The manuscript remains the sole authority; nothing in this directory edits `book-src/` or normative code.

> **Note:** Neo4j and NeoDash are retired from the consolidated k3s Helm stack (`tools/helm/`), which uses DuckDB `graph.*` views and PostgreSQL `silver.*`/`gold.*`. This directory remains available as an optional standalone Docker tooling surface.

## Contents

- `neo4j.sh` — Pure-Docker lifecycle script managing local **Neo4j 5** and **NeoDash** containers (`up`, `seed`, `down`, `reset`, `status`, `logs`, `shell`), persisting data under `target/neo4j/data/` (gitignored).
- `export_neo4j.py` — Pure Python stdlib exporter generating `seed.cypher` (zero-APOC, idempotent Neo4j 5+ script including the `:_Neodash_Dashboard` node) and normalized CSVs under `target/neo4j/` (gitignored).
- `queries.cypher` — Curated Neo4j 5+ query library covering topological invariants, `Cone(L_i)` traversal, lateral `J(7,3)` bridges, non-compensatory Leontief floors `min(E, V, G)`, guard-site coverage, provenance ledger, symbol collisions, and optional GDS centrality.
- `neodash-dashboard.json` — Ready-to-import 4-page NeoDash v2.4 dashboard (`Overview & Invariants`, `Dual Atlas (G1 & J(7,3))`, `Guard Sites & Leontief`, `Provenance & Formal Proofs`).

## Quickstart (One-Command Local Docker: Neo4j + NeoDash)

1. Start Neo4j (`127.0.0.1:7474` / `7687`), export and load `book-src/` + the dashboard node into Neo4j, and open NeoDash (`127.0.0.1:5005`) already connected and auto-loaded:

```bash
./tools/neo4j/neo4j.sh up
```

Then open `http://127.0.0.1:5005` — the dashboard loads automatically with zero manual import steps.

2. Optional flags and modes:

- Load only the 35-order dual atlas (skipping Appendix C/D/G/Lean provenance): `./tools/neo4j/neo4j.sh up --atlas-only`
- Re-export and re-seed after editing `book-src/` or `neodash-dashboard.json`: `./tools/neo4j/neo4j.sh seed`
- Start NeoDash in **editor mode** (the dashboard is still pre-saved inside Neo4j under **Load Dashboard → From Neo4j**):

```bash
NEODASH_STANDALONE=false ./tools/neo4j/neo4j.sh up
```

3. Stop and remove containers while preserving local data:

```bash
./tools/neo4j/neo4j.sh down
```

## Standalone Export (External Neo4j / AuraDB)

```bash
python3 tools/neo4j/export_neo4j.py
cypher-shell -u neo4j -p <password> -f target/neo4j/seed.cypher
```

This also saves `"Stochology Knowledge Graph & Dual Atlas"` as a `:_Neodash_Dashboard` node in Neo4j (pass `--no-dashboard` to skip). Alternatively, paste `target/neo4j/seed.cypher` into Neo4j Browser / AuraDB Workspace, or import the CSVs from `target/neo4j/csv/` using Neo4j Data Importer / `LOAD CSV`.
