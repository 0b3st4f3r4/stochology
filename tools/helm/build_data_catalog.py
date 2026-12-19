#!/usr/bin/env python3
"""Generate the complete Stochology Data Catalog (JSON for robots/agents + Markdown for humans).

Introspects every data & observability source across the unified k3s stack:
  1. Lakehouse Medallion & Graph Views (DuckDB + Parquet: bronze.*, silver.*, gold.*, graph.*, meta.*, plus PG gold.v_*)
  2. PostgreSQL Telemetry, Blackboard Mirror & Semantic Vectors (ops.*, review.*, lake.*)
  3. Review Blackboard SQLite (optional read-only tables when present)
  4. Observability Streams (Grafana Loki log streams & VictoriaMetrics/Prometheus host/k3s metric families)

Outputs:
  - <lakehouse-dir>/data-catalog.json
  - <lakehouse-dir>/DATA_CATALOG.md
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sqlite3
import sys
import urllib.error
from collections import Counter
from pathlib import Path
from typing import Any

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from _stoch_corpus import git_head as _git_head
from _stoch_corpus import http_json as _http_json
from helm._common import (
    add_pg_args,
    connect_pg,
    open_sqlite_readonly,
)
from helm._common import (
    quote_sql_ident as _quote_sql_ident,
)

DEFAULT_LAKEHOUSE_DIR = REPO_ROOT / "target" / "lakehouse"
DEFAULT_REVIEW_DB = (
    Path(os.environ.get("STOCHOLOGY_REVIEW_ROOT") or (Path.home() / "stochology-review"))
    / "blackboard"
    / "book_review.sqlite"
)


AUTHORITY_RULE = (
    "Chapters in book-src/ govern all derived artifacts (Lakehouse Parquet/DuckDB, graph.* views, "
    "PostgreSQL + pgvector, Grafana views, and this catalog). Any divergence is repaired "
    "in the downstream artifact unless the chapter itself contains a verified error."
)

def _info_schema_columns(rows: list[tuple[Any, ...]]) -> list[dict[str, Any]]:
    return [{"name": c, "type": t, "nullable": (n == "YES")} for c, t, n in rows]

# --- Domain metadata registries ---

LAKEHOUSE_DESCRIPTIONS: dict[str, str] = {
    "bronze.chapters": "Raw chapter markdown extracts for Prologue (00) and Chapters 01–104 with file hashes and byte sizes.",
    "bronze.orders": "Raw Part V quotient declarations extracted verbatim from chapter Quotient blockquotes and Appendix B Table B.1.",
    "bronze.sources": "Raw bibliographic entries parsed from Appendix C primary sources.",
    "bronze.claims": "Raw claim-ledger rows parsed from Appendix D linking empirical/conceptual claims to named sources.",
    "bronze.glossary": "Raw glossary terms and definitions extracted from Appendix G.",
    "bronze.symbols": "Raw mathematical and formal symbol declarations extracted from Appendix G.",
    "bronze.theorems": "Raw formal theorem statements and chapter references extracted across the corpus.",
    "silver.chapters": "Normalized chapter registry (00–104) with part mapping, word counts, outcomes count, and Bridge structure.",
    "silver.chunks": "Section-level manuscript chunks prepared for full-text search (GIN tsvector) and dense vector embeddings (pgvector HNSW).",
    "silver.claims": "Normalized Appendix D claim ledger joined to Appendix C citation keys and warrant types.",
    "silver.edges_g1": "Directed Cone(Q_i) inheritance edges of the 35-quotient dependency DAG G1 across Strata S1–S7 (83 edges).",
    "silver.edges_j73": "Quotient-projected P7□J(7,3) coupling edges connecting Part V quotients with adjacent Vandermonde/fiber triples.",
    "silver.entry_door_orders": "Bridge mapping linking the 7 stratum working rooms (entry doors) to their anchor Part V quotients.",
    "silver.entry_doors": "Seven stratum working rooms indexing the Stochology manuscript for distinct reader trajectories.",
    "silver.glossary": "Normalized glossary vocabulary across classical, technical, and political concepts.",
    "silver.guard_sites": "Canonical seven guard sites (T1–T7) spanning laminar Part VI and superposed Part VII trajectories.",
    "silver.orders": "Normalized 35 quotients (S1R1–S7R5, 245 configurations) mapped monotonically to Chapters 56–90 with Vandermonde exposure regimes and endogenous/exogenous fiber splits (S0 51–55 is indexed in chapters).",
    "silver.sources": "Normalized Appendix C bibliography with parsed publication years, citation keys, and author labels.",
    "silver.symbols": "Normalized corpus symbol index with canonical notation and chapter anchors.",
    "silver.theorem_chapters": "Many-to-many linkage between formal theorems and the chapters where they are proved or applied.",
    "silver.theorems": "Normalized theorem registry across epistemic, cybernetic, and governance invariants.",
    "gold.leontief_orders": "Non-compensatory Leontief minimum diagnostic mart over the 35 quotients (M_Leontief = min(E, V, G); never a weighted sum).",
    "gold.stratum_regime_mart": "Stratum-by-regime aggregation across S1–S7 summarizing quotient counts, 245 micro-configurations, and triad profiles.",
    "gold.entry_door_mart": "Curated entry-door rollups combining quotient coverage, strata span, and guard-site reach.",
    "gold.manuscript_parts_mart": "Part-level (Prologue + Parts I–VII) chapter counts, word volumes, and citation densities.",
    "gold.bibliographic_decades_mart": "Historical citation distribution by decade across Appendix C primary sources.",
    "gold.top_sources_mart": "Most frequently referenced primary sources ranked across chapters and claim-ledger citations.",
    "gold.audit_gates_mart": "Summary of deterministic structural and custody audit gates tracked against the manuscript build.",
    "gold.v_vector_readiness": "PostgreSQL view tracking silver.chunks (384-d halfvec HNSW + FTS GIN) readiness; active 1024-d BAAI/bge-m3 review vectors live in pg.lake.* (summarized by gold.v_lake_vector_summary).",
    "gold.v_lake_vector_summary": "PostgreSQL summary view aggregating active 1024-d BAAI/bge-m3 pgvector counts across lake.sections_semantic, lake.definitions_propositions, lake.claims_sources, and lake.findings_memory.",
    "gold.v_topology_summary": "PostgreSQL summary view of Part V quotients, G1 DAG edges, and P7□J(7,3) lateral couplings.",
    "graph.v_topology_summary": "DuckDB view reporting Part V quotient count (35), G1 DAG edges (83), J(7,3) couplings, and lateral bridges.",
    "graph.v_g1_cone": "Recursive DuckDB transitive-closure view computing ancestral causal cones Cone(Q_i) over silver.edges_g1.",
    "graph.v_j73_lateral_bridges": "DuckDB view joining lateral P7□J(7,3) edges to source/target quotient strata and regimes.",
    "graph.v_guard_site_coverage": "DuckDB view joining T1–T7 guard sites to laminar Part VI and superposed Part VII chapters.",
    "graph.v_leontief_entry_doors": "DuckDB view computing non-compensatory min(E, V, G) profiles across the entry doors.",
    "graph.v_theorem_traceability": "DuckDB view tracing Lean 4 theorems through chapters and Part V quotients.",
    "meta.build_manifest": "Immutable build provenance ledger recording Parquet paths, row counts, byte sizes, SHA-256 digests, and git HEAD.",
}

OPS_DESCRIPTIONS: dict[str, str] = {
    "ops.agents": "Sanitized registry of OpenClaw agents, assigned Stochology skills, blind-oracle flags, and session counts.",
    "ops.sessions": "Tracked OpenClaw agent sessions with status, model, and activity timestamps (read-only sanitized mirror).",
    "ops.cron_jobs": "Scheduled OpenClaw automation jobs, cron expressions, run durations, and error counters.",
    "ops.audit_events": "Sanitized OpenClaw tool and control-plane audit event log (tokens/secrets redacted at ingestion).",
    "ops.gateway_boots": "OpenClaw gateway lifecycle boot records (PID, startup/completion times, outcomes).",
    "ops.log_summary": "Daily aggregate OpenClaw log counts grouped by level, subsystem, and agent_id.",
    "ops.provider_usage": "Aggregated OpenClaw token, runtime, abort, billing-mode, and estimated-cost telemetry per provider and model.",
    "ops.daily_usage": "Daily per-agent, per-provider, and per-model OpenClaw LLM turn, token, billing-mode, and cost rollups decoded from transcript events.",
    "ops.provider_quotas": "Unified provider quota/billing windows (SuperGrok/OpenRouter live windows plus Google AI Ultra and OpenAI Codex local telemetry).",
    "ops.audit_summary": "Daily aggregated counts and durations of OpenClaw audit events by agent, kind, action, status, and error code.",
    "ops.sync_runs": "Watermark audit log of each sync_openclaw_ops.py execution into PostgreSQL.",
}

LAKE_DESCRIPTIONS: dict[str, str] = {
    "lake.sections_semantic": "Dense 1024-d semantic vectors (BAAI/bge-m3) + content checksums over Stochology review sections.",
    "lake.definitions_propositions": "Dense 1024-d semantic vectors over extracted manuscript definitions and propositions.",
    "lake.claims_sources": "Dense 1024-d semantic vectors over claim-ledger rows and primary source attributions.",
    "lake.findings_memory": "Dense 1024-d semantic vectors over arbiter review findings and verdicts.",
}

BLACKBOARD_DESC: dict[str, str] = {
    "arbiter_verdicts": "Non-compensatory arbiter decisions and failure tags emitted per manuscript section during automated review.",
    "audit_map": "Section-level audit map recording axis/guard signatures, core operators, central theses, and declared boundaries.",
    "book_snapshot": "Immutable git commit SHA and tree hash snapshot anchors for review runs.",
    "chapters": "Review-blackboard chapter index mirroring book-src/ chapters and appendices.",
    "claim_ledger": "Blackboard copy of Appendix D claims cross-checked during review.",
    "extracted_entities": "Structured entities (definitions, formulas, citations, claims) extracted per section.",
    "glossary_entries": "Blackboard copy of Appendix G glossary entries used for terminology consistency checks.",
    "graph_edges": "Multi-dimensional review knowledge graph edges across sections, concepts, and citations.",
    "graph_hyperedges": "35-quotient triadic hyperedges captured in the review blackboard graph.",
    "graph_nodes": "Multi-dimensional review graph nodes tagged with axis, stratum, and custody tier.",
    "outbox_events": "Transactional outbox events synchronizing review blackboard updates to downstream stores.",
    "pending_blackboard_updates": "Staging queue for unapplied blackboard mutations.",
    "pilot_budget_log": "Token and cost accounting log per section, agent role, and model.",
    "review_proposals": "Blind specialist review proposals and structured findings per section.",
    "sections": "Section-granularity manuscript text hashes and custody-tier classifications.",
    "shadow_evals": "Shadow evaluation metrics for candidate review models.",
    "sources_bibliography": "Blackboard copy of Appendix C bibliographic records.",
}


def _make_dataset(
    *,
    dataset_id: str,
    name: str,
    fqn: str,
    source: str,
    layer: str,
    kind: str,
    description: str,
    columns: list[dict[str, Any]],
    tags: list[str],
    lineage: dict[str, list[str]],
    sample_queries: list[dict[str, Any]],
    row_count: int | None = None,
    file_bytes: int | None = None,
    sha256: str | None = None,
    **extra: Any,
) -> dict[str, Any]:
    return {
        "id": dataset_id,
        "name": name,
        "fqn": fqn,
        **extra,
        "source": source,
        "layer": layer,
        "kind": kind,
        "description": description,
        "row_count": row_count,
        "file_bytes": file_bytes,
        "sha256": sha256,
        "columns": columns,
        "tags": tags,
        "lineage": lineage,
        "authority_rule": AUTHORITY_RULE,
        "sample_queries": sample_queries,
    }


def _lakehouse_tags(schema: str, table: str) -> list[str]:
    tags = ["read-only", "pii:false", f"layer:{schema}", "medallion"]
    fq = f"{schema}.{table}"
    if fq == "gold.leontief_orders":
        tags.extend(["leontief-non-compensatory", "nuclear-triad", "part-v"])
    if fq in ("silver.chunks", "gold.v_vector_readiness"):
        tags.extend(["pgvector-hnsw", "fts-gin", "rag-ready"])
    if fq == "gold.v_lake_vector_summary":
        tags.extend(["pgvector-hnsw", "bge-m3", "rag-ready"])
    if fq in ("silver.orders", "silver.edges_g1", "silver.edges_j73", "silver.guard_sites"):
        tags.extend(["graph-topology", "johnson-j73", "cone-homomorphism"])
    if fq in ("bronze.claims", "silver.claims", "bronze.sources", "silver.sources", "gold.top_sources_mart"):
        tags.append("provenance")
    if fq == "meta.build_manifest":
        tags.extend(["sha256-verified", "lineage"])
    return sorted(set(tags))


def _lakehouse_lineage(schema: str, table: str) -> dict[str, list[str]]:
    if schema == "bronze":
        return {
            "upstream": ["book-src/"],
            "downstream": [f"silver.{table}", "target/lakehouse/catalog.duckdb"],
        }
    if schema == "silver":
        down = ["postgres:silver." + table, "grafana", "query-gateway"]
        if table in ("orders", "chapters", "guard_sites", "entry_doors", "theorems", "edges_g1", "edges_j73"):
            down.append("graph.*")
        if table in ("orders", "chapters", "sources", "entry_doors"):
            down.append("gold.*")
        return {
            "upstream": ["book-src/", f"bronze.{table}" if table in ("chapters", "orders", "sources", "claims", "glossary", "symbols", "theorems") else "bronze.*"],
            "downstream": sorted(set(down)),
        }
    if schema == "gold":
        if table == "v_vector_readiness":
            return {
                "upstream": ["book-src/", "bronze.chapters", "silver.chunks", "postgres:silver.chunks"],
                "downstream": ["grafana", "query-gateway"],
            }
        if table == "v_lake_vector_summary":
            return {
                "upstream": [
                    "lake.sections_semantic",
                    "lake.definitions_propositions",
                    "lake.claims_sources",
                    "lake.findings_memory",
                ],
                "downstream": ["grafana", "query-gateway"],
            }
        return {
            "upstream": ["book-src/", "bronze.*", "silver.*"],
            "downstream": [f"postgres:gold.{table}", "grafana", "query-gateway"],
        }
    if schema == "graph":
        return {
            "upstream": ["book-src/", "silver.orders", "silver.edges_g1", "silver.edges_j73", "silver.guard_sites", "silver.theorems"],
            "downstream": ["target/lakehouse/catalog.duckdb", "query-gateway"],
        }
    return {
        "upstream": ["book-src/", "bronze.*", "silver.*", "gold.*"],
        "downstream": ["postgres:meta.build_manifest", "query-gateway", "data-catalog"],
    }


def collect_lakehouse_datasets(lakehouse_dir: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    datasets: list[dict[str, Any]] = []
    manifest_path = lakehouse_dir / "manifest.json"
    duckdb_path = lakehouse_dir / "catalog.duckdb"
    manifest_by_fq: dict[str, dict[str, Any]] = {}
    manifest_meta: dict[str, Any] = {}

    if manifest_path.is_file():
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest_meta = {"built_at_utc": m.get("built_at_utc"), "git_head": m.get("git_head")}
        for item in m.get("layers") or []:
            fq = f"{item.get('layer')}.{item.get('table_name')}"
            manifest_by_fq[fq] = item

    if not duckdb_path.is_file():
        return datasets, manifest_meta

    con = duckdb.connect(str(duckdb_path), read_only=True)
    try:
        tables = con.execute(
            """
            SELECT table_schema, table_name, table_type
            FROM information_schema.tables
            WHERE table_schema IN ('bronze', 'silver', 'gold', 'graph', 'meta')
            ORDER BY
              CASE table_schema WHEN 'bronze' THEN 1 WHEN 'silver' THEN 2 WHEN 'gold' THEN 3 WHEN 'graph' THEN 4 ELSE 5 END,
              table_name
            """
        ).fetchall()

        for schema, tbl, ttype in tables:
            fq = f"{schema}.{tbl}"
            row_count = con.execute(
                f"SELECT COUNT(*) FROM {_quote_sql_ident(schema)}.{_quote_sql_ident(tbl)}"
            ).fetchone()[0]
            cols_rows = con.execute(
                """
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_schema = ? AND table_name = ?
                ORDER BY ordinal_position
                """,
                [schema, tbl],
            ).fetchall()
            columns = _info_schema_columns(cols_rows)
            m_info = manifest_by_fq.get(fq, {})
            parquet_rel = m_info.get("parquet_path")
            samples = [
                {
                    "title": f"Preview {fq} (DuckDB Lakehouse)",
                    "language": "sql",
                    "engine": "query-gateway:/query",
                    "query": f"SELECT * FROM lh.{fq} LIMIT 20",
                }
            ]
            if parquet_rel:
                samples.append(
                    {
                        "title": f"Direct Parquet scan ({parquet_rel})",
                        "language": "sql",
                        "engine": "query-gateway:/query",
                        "query": f"SELECT COUNT(*) AS rows FROM read_parquet('/lakehouse/{parquet_rel}')",
                    }
                )
            if fq == "gold.leontief_orders":
                samples.append(
                    {
                        "title": "Federated JOIN: DuckDB Leontief Orders x PostgreSQL Vector Readiness",
                        "language": "sql",
                        "engine": "query-gateway:/query",
                        "query": (
                            "SELECT o.id, o.stratum, o.regime, o.sig_min, o.binding_axes, "
                            "v.source_type, v.total_chunks, v.fts_ready_chunks, v.embedded_chunks "
                            "FROM lh.gold.leontief_orders o "
                            "CROSS JOIN pg.gold.v_vector_readiness v "
                            "WHERE v.source_type = 'chapter' "
                            "ORDER BY o.sig_min ASC, o.id ASC LIMIT 15"
                        ),
                    }
                )

            datasets.append(
                _make_dataset(
                    dataset_id=f"lakehouse.{fq}",
                    name=tbl,
                    fqn=f"lh.{fq}",
                    postgres_fqn=f"pg.{fq}" if schema in ("silver", "gold", "meta") else None,
                    parquet_path=f"/lakehouse/{parquet_rel}" if parquet_rel else None,
                    source="lakehouse",
                    layer=schema,
                    kind="parquet_table" if parquet_rel else ttype.lower(),
                    description=LAKEHOUSE_DESCRIPTIONS.get(
                        fq, f"Stochology Medallion {schema} table '{tbl}'."
                    ),
                    row_count=int(row_count),
                    file_bytes=m_info.get("file_bytes"),
                    sha256=m_info.get("sha256"),
                    columns=columns,
                    tags=_lakehouse_tags(schema, tbl),
                    lineage=_lakehouse_lineage(schema, tbl),
                    sample_queries=samples,
                )
            )
    finally:
        con.close()

    return datasets, manifest_meta


def collect_postgres_ops_and_views(
    pg_host: str, pg_port: int, pg_db: str, pg_user: str, pg_password: str
) -> list[dict[str, Any]]:
    datasets: list[dict[str, Any]] = []
    try:
        import psycopg2  # type: ignore
        from psycopg2 import sql as pg_sql  # type: ignore
    except ImportError:
        return datasets

    try:
        conn = connect_pg(pg_host, pg_port, pg_db, pg_user, pg_password, connect_timeout=5)
    except (psycopg2.Error, OSError) as exc:
        print(f"Warning: PostgreSQL catalog introspection skipped: {exc}", file=sys.stderr)
        return datasets

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT table_schema, table_name, table_type
                FROM information_schema.tables
                WHERE table_schema IN ('ops', 'review', 'lake')
                   OR (table_schema = 'gold' AND table_type = 'VIEW')
                ORDER BY table_schema, table_name
                """
            )
            objects = cur.fetchall()
            for schema, tbl, ttype in objects:
                fq = f"{schema}.{tbl}"
                cur.execute(
                    pg_sql.SQL("SELECT COUNT(*) FROM {}.{}").format(
                        pg_sql.Identifier(schema),
                        pg_sql.Identifier(tbl),
                    )
                )
                row_count = int(cur.fetchone()[0])
                cur.execute(
                    """
                    SELECT column_name, data_type, is_nullable
                    FROM information_schema.columns
                    WHERE table_schema = %s AND table_name = %s
                    ORDER BY ordinal_position
                    """,
                    (schema, tbl),
                )
                columns = _info_schema_columns(cur.fetchall())
                schema_meta: dict[str, tuple[list[str], dict[str, list[str]]]] = {
                    "ops": (
                        ["read-only", "pii:false", "openclaw-ops", "redacted", "layer:ops"],
                        {
                            "upstream": ["~/.openclaw/openclaw.json", "~/.openclaw/state/openclaw.sqlite", "~/.openclaw/logs"],
                            "downstream": [f"postgres:{fq}", "grafana:stochology-openclaw-ops", "query-gateway"],
                        },
                    ),
                    "review": (
                        ["read-only", "pii:false", "review-blackboard", "mvcc", "layer:review"],
                        {
                            "upstream": ["~/stochology-review/blackboard/book_review.sqlite"],
                            "downstream": [f"postgres:{fq}", "query-gateway"],
                        },
                    ),
                    "lake": (
                        ["read-only", "pii:false", "pgvector-hnsw", "bge-m3", "layer:lake"],
                        {
                            "upstream": ["~/stochology-review/blackboard/book_review.sqlite"],
                            "downstream": [f"postgres:{fq}", "query-gateway"],
                        },
                    ),
                }
                if schema in schema_meta:
                    tags, lineage = schema_meta[schema]
                else:
                    tags = _lakehouse_tags(schema, tbl)
                    lineage = _lakehouse_lineage(schema, tbl)
                samples = [
                    {
                        "title": f"Query pg.{fq} via Federated Gateway",
                        "language": "sql",
                        "engine": "query-gateway:/query",
                        "query": f"SELECT * FROM pg.{fq} LIMIT 25",
                    }
                ]
                if fq == "ops.agents":
                    samples.append(
                        {
                            "title": "Federated Cross-DB: OpenClaw Agents & Lakehouse Order Count",
                            "language": "sql",
                            "engine": "query-gateway:/query",
                            "query": (
                                "SELECT a.agent_id, a.name, a.primary_model, a.skills_count, "
                                "(SELECT COUNT(*) FROM lh.gold.leontief_orders) AS total_orders "
                                "FROM pg.ops.agents a ORDER BY a.skills_count DESC"
                            ),
                        }
                    )
                datasets.append(
                    _make_dataset(
                        dataset_id=f"postgres.{fq}",
                        name=tbl,
                        fqn=f"pg.{fq}",
                        source="postgres",
                        layer=schema,
                        kind="postgres_view" if ttype == "VIEW" else "postgres_table",
                        description=(
                            OPS_DESCRIPTIONS.get(fq)
                            or LAKE_DESCRIPTIONS.get(fq)
                            or (BLACKBOARD_DESC.get(tbl) if schema == "review" else None)
                            or LAKEHOUSE_DESCRIPTIONS.get(fq)
                            or f"PostgreSQL {schema} {ttype.lower()} '{tbl}'."
                        ),
                        row_count=row_count,
                        columns=columns,
                        tags=tags,
                        lineage=lineage,
                        sample_queries=samples,
                    )
                )
    finally:
        conn.close()

    return datasets


def collect_review_blackboard_datasets(db_path: Path) -> list[dict[str, Any]]:
    datasets: list[dict[str, Any]] = []
    if not db_path.is_file():
        return datasets

    db_bytes = db_path.stat().st_size
    try:
        scon = open_sqlite_readonly(db_path)
    except (OSError, sqlite3.Error) as exc:
        print(f"Warning: review blackboard {db_path} skipped: {exc}", file=sys.stderr)
        return datasets

    try:
        tables = [
            row[0]
            for row in scon.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        ]
        for tbl in tables:
            q_tbl = _quote_sql_ident(tbl)
            cnt = int(scon.execute(f"SELECT COUNT(*) FROM {q_tbl}").fetchone()[0])
            col_rows = scon.execute(f"PRAGMA table_info({q_tbl})").fetchall()
            columns = [
                {"name": r[1], "type": r[2] or "TEXT", "nullable": (r[3] == 0)}
                for r in col_rows
            ]
            datasets.append(
                _make_dataset(
                    dataset_id=f"review_blackboard.{tbl}",
                    name=tbl,
                    fqn=f"review.main.{tbl}",
                    source="review_blackboard",
                    layer="blackboard",
                    kind="sqlite_table",
                    description=BLACKBOARD_DESC.get(
                        tbl, f"Stochology Review Blackboard SQLite table '{tbl}'."
                    ),
                    row_count=cnt,
                    file_bytes=db_bytes,
                    columns=columns,
                    tags=["read-only", "pii:false", "review-blackboard", "sqlite", "custody-audit"],
                    lineage={
                        "upstream": ["book-src/", "stochology-review"],
                        "downstream": ["query-gateway:review.*", "data-catalog"],
                    },
                    sample_queries=[
                        {
                            "title": f"Preview review.main.{tbl}",
                            "language": "sql",
                            "engine": "query-gateway:/query",
                            "query": f"SELECT * FROM review.main.{q_tbl} LIMIT 20",
                        }
                    ],
                )
            )
    finally:
        scon.close()

    return datasets


def collect_observability_datasets(loki_url: str, prom_url: str) -> list[dict[str, Any]]:
    datasets: list[dict[str, Any]] = []

    if loki_url and loki_url.strip():
        # 1. Grafana Loki stream catalog
        loki_labels = ["agent_id", "filename", "job", "level", "service", "service_name", "subsystem"]
        try:
            resp = _http_json(f"{loki_url.rstrip('/')}/loki/api/v1/labels")
            if isinstance(resp.get("data"), list) and resp["data"]:
                loki_labels = sorted(str(x) for x in resp["data"])
        except (urllib.error.URLError, OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
            print(f"Warning: Loki label discovery failed: {exc}", file=sys.stderr)

        datasets.append(
            _make_dataset(
                dataset_id="loki.openclaw_logs",
                name="openclaw_logs",
                fqn='loki:{job="openclaw"}',
                source="loki",
                layer="logs",
                kind="log_stream",
                description=(
                    "Grafana Loki 3.4.2 structured JSONL log stream ingested from ~/.openclaw/logs by "
                    "Grafana Alloy with regex token/secret redaction and 720h retention."
                ),
                columns=[
                    {"name": lbl, "type": "loki_label", "nullable": False} for lbl in loki_labels
                ]
                + [
                    {"name": "message", "type": "jsonl_field", "nullable": True},
                    {"name": "timestamp", "type": "rfc3339_ns", "nullable": False},
                ],
                tags=["read-only", "pii:false", "observability", "logs", "secret-redacted", "loki"],
                lineage={
                    "upstream": ["~/.openclaw/logs", "stochology-alloy (redacted)"],
                    "downstream": ["stochology-loki:3100", "grafana:stochology-openclaw-ops"],
                },
                sample_queries=[
                    {
                        "title": "Recent OpenClaw error & warning logs",
                        "language": "logql",
                        "engine": "grafana:stochology-loki",
                        "query": '{job="openclaw", level=~"warn|error"} | json',
                    },
                    {
                        "title": "Log rate by subsystem (5m window)",
                        "language": "logql",
                        "engine": "grafana:stochology-loki",
                        "query": 'sum by (subsystem) (rate({job="openclaw"}[5m]))',
                    },
                ],
            )
        )

    if not prom_url or not prom_url.strip():
        return datasets

    # 2. Prometheus / VictoriaMetrics metric families
    prom_metric_count = None
    try:
        resp = _http_json(f"{prom_url.rstrip('/')}/api/v1/label/__name__/values")
        if isinstance(resp.get("data"), list):
            prom_metric_count = len(resp["data"])
    except (urllib.error.URLError, OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f"Warning: Prometheus metric discovery failed: {exc}", file=sys.stderr)

    prom_families = [
        {
            "id": "prometheus.node_exporter",
            "name": "node_exporter_host_metrics",
            "fqn": "prom:job=\"node-exporter\"",
            "description": "Linux host hardware telemetry (CPU modes, memory/cached/available, swap, disk I/O, root filesystem usage, load average, network RX/TX).",
            "cols": [
                ("node_cpu_seconds_total", "counter"),
                ("node_memory_MemTotal_bytes", "gauge"),
                ("node_memory_MemAvailable_bytes", "gauge"),
                ("node_filesystem_avail_bytes", "gauge"),
                ("node_load1", "gauge"),
                ("node_disk_read_bytes_total", "counter"),
                ("node_network_receive_bytes_total", "counter"),
            ],
            "upstream": ["/proc:ro", "/sys:ro", "/:ro", "stochology-node-exporter:9100"],
            "sample_queries": [
                {
                    "title": "Host CPU Utilization (%)",
                    "language": "promql",
                    "engine": "grafana:stochology-prom",
                    "query": '100 * (1 - avg(rate(node_cpu_seconds_total{mode="idle"}[2m])))',
                },
                {
                    "title": "Host Memory Used (%)",
                    "language": "promql",
                    "engine": "grafana:stochology-prom",
                    "query": "100 * (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes))",
                },
            ],
        },
        {
            "id": "prometheus.kube_state_metrics",
            "name": "kube_state_metrics_cluster_objects",
            "fqn": "prom:job=\"kube-state-metrics\"",
            "description": "Kubernetes object state metrics across stochology and kube-system namespaces (pod phases, restarts, requests/limits, deployments, nodes).",
            "cols": [
                ("kube_pod_status_phase", "gauge"),
                ("kube_pod_container_status_restarts_total", "counter"),
                ("kube_pod_container_resource_requests", "gauge"),
                ("kube_pod_container_resource_limits", "gauge"),
                ("kube_deployment_status_replicas_available", "gauge"),
                ("kube_node_status_condition", "gauge"),
            ],
            "upstream": ["k3s-apiserver (read-only RBAC)", "stochology-kube-state-metrics:8080"],
            "sample_queries": [
                {
                    "title": "Running Pods by Namespace",
                    "language": "promql",
                    "engine": "grafana:stochology-prom",
                    "query": 'sum by (namespace) (kube_pod_status_phase{phase="Running"})',
                },
                {
                    "title": "Top Container Restarts",
                    "language": "promql",
                    "engine": "grafana:stochology-prom",
                    "query": 'topk(10, sum by (namespace, pod) (kube_pod_container_status_restarts_total{namespace=~"stochology|kube-system"}))',
                },
            ],
        },
        {
            "id": "prometheus.kubelet_cadvisor",
            "name": "kubelet_cadvisor_container_metrics",
            "fqn": "prom:job=\"kubelet-cadvisor\"",
            "description": "Per-container cAdvisor CPU usage, memory working set/RSS, and CPU throttling scraped via k3s API proxy for stack optimization.",
            "cols": [
                ("container_memory_working_set_bytes", "gauge"),
                ("container_memory_rss", "gauge"),
                ("container_cpu_usage_seconds_total", "counter"),
                ("container_cpu_cfs_throttled_periods_total", "counter"),
            ],
            "upstream": ["k3s kubelet /metrics/cadvisor", "stochology-prometheus:9090"],
            "sample_queries": [
                {
                    "title": "Top Pods by Memory Working Set (MB)",
                    "language": "promql",
                    "engine": "grafana:stochology-prom",
                    "query": 'topk(12, sum by (namespace, pod) (container_memory_working_set_bytes{container!="",namespace=~"stochology|kube-system"}) / 1024 / 1024)',
                },
                {
                    "title": "Top Pods by CPU Usage (mCores)",
                    "language": "promql",
                    "engine": "grafana:stochology-prom",
                    "query": 'topk(12, 1000 * sum by (namespace, pod) (rate(container_cpu_usage_seconds_total{container!="",namespace=~"stochology|kube-system"}[2m])))',
                },
            ],
        },
        {
            "id": "prometheus.observability_self",
            "name": "observability_stack_metrics",
            "fqn": "prom:job=~\"prometheus|loki|alloy\"",
            "description": "Internal self-monitoring metrics for Prometheus TSDB, Loki ingester/querier, and Alloy log pipeline health.",
            "cols": [
                ("up", "gauge"),
                ("prometheus_tsdb_head_series", "gauge"),
                ("loki_ingester_streams_created_total", "counter"),
                ("alloy_component_controller_running_components", "gauge"),
            ],
            "upstream": ["stochology-prometheus:9090", "stochology-loki:3100", "stochology-alloy:12345"],
            "sample_queries": [
                {
                    "title": "Scrape Target Health (up)",
                    "language": "promql",
                    "engine": "grafana:stochology-prom",
                    "query": "up",
                }
            ],
        },
    ]

    for fam in prom_families:
        datasets.append(
            _make_dataset(
                dataset_id=fam["id"],
                name=fam["name"],
                fqn=fam["fqn"],
                source="prometheus",
                layer="metrics",
                kind="metric_family",
                description=fam["description"],
                row_count=prom_metric_count if fam["id"] == "prometheus.observability_self" else None,
                columns=[{"name": cname, "type": ctype, "nullable": False} for cname, ctype in fam["cols"]],
                tags=["read-only", "pii:false", "observability", "metrics", "k3s-optimization", "prometheus"],
                lineage={
                    "upstream": fam["upstream"],
                    "downstream": ["stochology-prometheus:9090", "grafana:k3s-host-optimization"],
                },
                sample_queries=fam["sample_queries"],
            )
        )

    return datasets


def render_markdown(catalog: dict[str, Any]) -> str:
    lines: list[str] = [
        "# Stochology Unified Data Catalog",
        "",
        f"- **Generated (UTC):** `{catalog['generated_at_utc']}`",
        f"- **Git HEAD:** `{catalog['git_head']}`",
        f"- **Total Cataloged Datasets:** `{catalog['summary']['total_datasets']}`",
        f"- **Authority Rule:** {catalog['authority_rule']}",
        "",
        "## Interactive & Machine Endpoints",
        "",
        "| Surface | URL | Purpose |",
        "| :--- | :--- | :--- |",
        "| Services Hub (Root Portal) | `http://127.0.0.1:8088/` (`http://catalog.stochology.local/`) | Live status and links to all dashboards, OpenClaw, databases, and Data Catalog |",
        "| Interactive Catalog & Query Playground | `http://127.0.0.1:8088/catalog` (`http://catalog.stochology.local/catalog`) | Human search, schema/lineage cards, live federated DuckDB SQL runner |",
        "| Machine-Readable Catalog JSON | `http://127.0.0.1:8088/catalog.json` | Full dataset inventory for agents/robots (`/catalog` also returns JSON for non-HTML `Accept`) |",
        "| Catalog Search API | `http://127.0.0.1:8088/catalog/search?q=leontief` | Filtered lookup by keyword, `source`, `layer`, `tag` |",
        "| Live Federated Catalogs | `http://127.0.0.1:8088/catalogs` | Attached DuckDB (`lh`, `pg`, `review`) + external engines |",
        "| OpenAPI 3.1 Specification | `http://127.0.0.1:8088/openapi.json` | Machine-discoverable API contract |",
        "| Read-Only Federated SQL | `POST http://127.0.0.1:8088/query` | Cross-DB DuckDB SQL (`lh.*`, `lh.graph.*`, `pg.*`, `review.*`, Parquet) |",
        "",
        "## End-to-End Lineage",
        "",
        "```text",
        "book-src/ (Authoritative Manuscript)",
        "  ├─► Bronze Parquet (raw extracts) ─► Silver Parquet (normalized) ─► Gold & Graph Views (Leontief, G1, J(7,3))",
        "  │                                       └─► PostgreSQL 17 + pgvector (silver.*, gold.*, meta.*, v_vector_readiness)",
        "  └─► Review Blackboard SQLite (review.main.*) ─► PostgreSQL (review.* MVCC mirror, lake.* 1024-d vectors)",
        "~/.openclaw/ (Agents, SQLite state, JSONL logs)",
        "  ├─► PostgreSQL ops.* (sanitized read-only telemetry)",
        "  └─► Grafana Alloy (secret-redacted) ─► Grafana Loki (720h retention)",
        "Host & k3s Cluster (node-exporter, kube-state-metrics, kubelet cAdvisor)",
        "  └─► VictoriaMetrics / Prometheus TSDB (15d retention) ─► Grafana k3s & Host Optimization Dashboard",
        "All Sources ─► Federated Query Gateway (DuckDB + Data Catalog UI & OpenAPI)",
        "```",
        "",
        "## Source Summary",
        "",
        "| Source | Layer(s) | Datasets |",
        "| :--- | :--- | ---: |",
    ]

    by_source: dict[str, list[dict[str, Any]]] = {}
    for ds in catalog["datasets"]:
        by_source.setdefault(ds["source"], []).append(ds)

    for src, items in by_source.items():
        layers = ", ".join(sorted({i["layer"] for i in items}))
        lines.append(f"| `{src}` | `{layers}` | {len(items)} |")

    lines.append("")

    for src, items in by_source.items():
        lines.append(f"## Source: `{src}`")
        lines.append("")
        lines.append("| Dataset ID | FQN | Layer | Kind | Rows | Size (B) | SHA-256 (prefix) | Tags |")
        lines.append("| :--- | :--- | :--- | :--- | ---: | ---: | :--- | :--- |")
        for ds in items:
            rc = str(ds["row_count"]) if ds.get("row_count") is not None else "—"
            fb = str(ds["file_bytes"]) if ds.get("file_bytes") is not None else "—"
            sha = f"`{ds['sha256'][:12]}`" if ds.get("sha256") else "—"
            tags = ", ".join(f"`{t}`" for t in (ds.get("tags") or [])[:5])
            lines.append(
                f"| `{ds['id']}` | `{ds['fqn']}` | `{ds['layer']}` | `{ds['kind']}` | {rc} | {fb} | {sha} | {tags} |"
            )
        lines.append("")

        for ds in items:
            lines.append(f"### `{ds['fqn']}` (`{ds['id']}`)")
            lines.append("")
            lines.append(ds["description"])
            lines.append("")
            up = " → ".join(ds.get("lineage", {}).get("upstream") or ["—"])
            down = ", ".join(ds.get("lineage", {}).get("downstream") or ["—"])
            lines.append(f"- **Lineage:** `{up}` ⇒ `{down}`")
            if ds.get("parquet_path"):
                lines.append(f"- **Parquet:** `{ds['parquet_path']}` (SHA-256: `{ds.get('sha256')}`)")
            lines.append(f"- **Tags:** {', '.join('`' + t + '`' for t in (ds.get('tags') or []))}")
            if ds.get("columns"):
                col_summary = ", ".join(f"`{c['name']}` ({c['type']})" for c in ds["columns"][:16])
                if len(ds["columns"]) > 16:
                    col_summary += f" … (+{len(ds['columns']) - 16} more)"
                lines.append(f"- **Schema:** {col_summary}")
            for sq in ds.get("sample_queries") or []:
                lines.append(f"- **Sample ({sq['title']}):**")
                lines.append(f"  ```{sq['language']}")
                lines.append(f"  {sq['query']}")
                lines.append("  ```")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_catalog(
    lakehouse_dir: Path,
    review_db: Path,
    pg_host: str,
    pg_port: int,
    pg_db: str,
    pg_user: str,
    pg_password: str,
    loki_url: str,
    prom_url: str,
) -> dict[str, Any]:
    lh_datasets, manifest_meta = collect_lakehouse_datasets(lakehouse_dir)
    pg_datasets = collect_postgres_ops_and_views(pg_host, pg_port, pg_db, pg_user, pg_password)
    bb_datasets = collect_review_blackboard_datasets(review_db)
    obs_datasets = collect_observability_datasets(loki_url, prom_url)

    all_datasets = lh_datasets + pg_datasets + bb_datasets + obs_datasets

    source_counts = dict(Counter(ds["source"] for ds in all_datasets))
    layer_counts = dict(Counter(ds["layer"] for ds in all_datasets))

    catalog = {
        "catalog_version": "1.0.0",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "git_head": manifest_meta.get("git_head") or _git_head(),
        "lakehouse_built_at_utc": manifest_meta.get("built_at_utc"),
        "authority_rule": AUTHORITY_RULE,
        "endpoints": {
            "hub": "http://127.0.0.1:8088/",
            "ui": "http://127.0.0.1:8088/catalog",
            "ingress": "http://catalog.stochology.local/catalog",
            "health": "http://127.0.0.1:8088/health",
            "catalogs": "http://127.0.0.1:8088/catalogs",
            "catalog_json": "http://127.0.0.1:8088/catalog.json",
            "catalog_search": "http://127.0.0.1:8088/catalog/search?q=",
            "query_sql": "http://127.0.0.1:8088/query",
            "openapi": "http://127.0.0.1:8088/openapi.json",
        },
        "lineage_graph": [
            {"from": "book-src/", "to": "lakehouse.bronze.*", "mechanism": "tools/lakehouse/build_lakehouse.py"},
            {"from": "lakehouse.bronze.*", "to": "lakehouse.silver.*", "mechanism": "DuckDB Medallion normalization"},
            {"from": "lakehouse.silver.*", "to": "lakehouse.gold.*", "mechanism": "Leontief & analytical marts"},
            {"from": "lakehouse.silver.*", "to": "lakehouse.graph.*", "mechanism": "DuckDB graph views (G1 cone, J(7,3), guard sites)"},
            {"from": "lakehouse.silver.*", "to": "postgres:silver.*", "mechanism": "deploy.sh seed COPY"},
            {"from": "lakehouse.gold.*", "to": "postgres:gold.*", "mechanism": "deploy.sh seed COPY"},
            {"from": "review_blackboard.*", "to": "postgres:review.*", "mechanism": "tools/helm/migrate_blackboard_to_pg.py"},
            {"from": "review_blackboard.*", "to": "postgres:lake.*", "mechanism": "pgvector 1024-d semantic index"},
            {"from": "~/.openclaw/", "to": "postgres:ops.*", "mechanism": "tools/helm/sync_openclaw_ops.py (read-only redacted)"},
            {"from": "~/.openclaw/logs", "to": "loki.openclaw_logs", "mechanism": "Grafana Alloy (secret-redacted)"},
            {"from": "host+k3s", "to": "prometheus.*", "mechanism": "node-exporter + kube-state-metrics + kubelet-cadvisor"},
            {"from": "all-sources", "to": "query-gateway", "mechanism": "Read-only federated DuckDB SQL + Data Catalog"},
        ],
        "summary": {
            "total_datasets": len(all_datasets),
            "by_source": source_counts,
            "by_layer": layer_counts,
        },
        "sources": sorted(source_counts.keys()),
        "datasets": all_datasets,
    }
    return catalog


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lakehouse-dir", type=Path, default=DEFAULT_LAKEHOUSE_DIR)
    parser.add_argument("--review-db", type=Path, default=DEFAULT_REVIEW_DB)
    add_pg_args(parser)
    parser.add_argument("--loki-url", default=os.environ.get("LOKI_URL", "http://127.0.0.1:3100"))
    parser.add_argument("--prometheus-url", default=os.environ.get("PROMETHEUS_URL", "http://127.0.0.1:9090"))
    args = parser.parse_args()

    args.lakehouse_dir.mkdir(parents=True, exist_ok=True)
    catalog = build_catalog(
        lakehouse_dir=args.lakehouse_dir,
        review_db=args.review_db,
        pg_host=args.pg_host,
        pg_port=args.pg_port,
        pg_db=args.pg_db,
        pg_user=args.pg_user,
        pg_password=args.pg_password,
        loki_url=args.loki_url,
        prom_url=args.prometheus_url,
    )

    json_path = args.lakehouse_dir / "data-catalog.json"
    md_path = args.lakehouse_dir / "DATA_CATALOG.md"
    json_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(catalog), encoding="utf-8")

    print(
        f"Generated Stochology Data Catalog: {catalog['summary']['total_datasets']} datasets "
        f"across {catalog['summary']['by_source']} -> {json_path} & {md_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
