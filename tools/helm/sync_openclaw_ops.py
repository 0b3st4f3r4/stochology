#!/usr/bin/env python3
"""Read-only, sanitized ingestion of OpenClaw operational telemetry into
PostgreSQL `ops.*` tables for Grafana observability.

Reads:
  - ~/.openclaw/openclaw.json (agent metadata only; never reads tokens/credentials)
  - ~/.openclaw/state/openclaw.sqlite (read-only: cron_jobs, audit_events, gateway_boot_lifecycle, agent_databases)
  - ~/.openclaw/agents/*/agent/openclaw-agent.sqlite (read-only: session_nodes, session_windows, transcript_events count)
  - ~/.openclaw/logs/openclaw-*.log (read-only aggregate summary by date, level, subsystem, agent_id)
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

DEFAULT_OPENCLAW_DIR = Path.home() / ".openclaw"

SECRET_PATTERNS = [
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-+/=]{8,}", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(?:sk-[A-Za-z0-9_\-]{12,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9\-]{10,}|AIza[0-9A-Za-z_\-]{20,})"), "[REDACTED]"),
    (re.compile(r"(openclaw_portal=)[0-9a-fA-F]{16,}"), r"\1[REDACTED]"),
    (re.compile(r"((?:token|api[_-]?key|password|secret|authorization)(?:\\?[\"'])?\s*[:=]\s*(?:\\?[\"'])?)[^\"'\s,&}\\\\]{12,}", re.IGNORECASE), r"\1[REDACTED]"),
]

DDL_SQL = """
CREATE SCHEMA IF NOT EXISTS ops;

CREATE TABLE IF NOT EXISTS ops.agents (
    agent_id          TEXT PRIMARY KEY,
    name              TEXT NOT NULL,
    emoji             TEXT,
    primary_model     TEXT,
    thinking_default  TEXT,
    cwd               TEXT,
    skills_count      INTEGER NOT NULL DEFAULT 0,
    skills_csv        TEXT NOT NULL DEFAULT '',
    is_blind_oracle   BOOLEAN NOT NULL DEFAULT FALSE,
    session_count     INTEGER NOT NULL DEFAULT 0,
    transcript_events INTEGER NOT NULL DEFAULT 0,
    db_size_bytes     BIGINT NOT NULL DEFAULT 0,
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ops.sessions (
    agent_id         TEXT NOT NULL,
    session_key      TEXT NOT NULL,
    session_id       TEXT,
    status           TEXT,
    display_name     TEXT,
    model            TEXT,
    created_at       TIMESTAMPTZ,
    updated_at       TIMESTAMPTZ,
    last_activity_at TIMESTAMPTZ,
    PRIMARY KEY (agent_id, session_key)
);

CREATE TABLE IF NOT EXISTS ops.cron_jobs (
    job_id             TEXT PRIMARY KEY,
    name               TEXT NOT NULL,
    declaration_key    TEXT,
    agent_id           TEXT,
    enabled            BOOLEAN NOT NULL DEFAULT TRUE,
    schedule_expr      TEXT,
    payload_kind       TEXT,
    last_status        TEXT,
    last_duration_ms   INTEGER,
    consecutive_errors INTEGER NOT NULL DEFAULT 0,
    last_run_at        TIMESTAMPTZ,
    next_run_at        TIMESTAMPTZ,
    updated_at         TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS ops.audit_events (
    sequence    BIGINT PRIMARY KEY,
    event_id    TEXT,
    occurred_at TIMESTAMPTZ,
    kind        TEXT,
    action      TEXT,
    status      TEXT,
    error_code  TEXT,
    agent_id    TEXT,
    tool_name   TEXT,
    duration_ms INTEGER
);

CREATE TABLE IF NOT EXISTS ops.gateway_boots (
    boot_id      TEXT PRIMARY KEY,
    pid          INTEGER,
    started_at   TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    outcome      TEXT,
    reason       TEXT
);

CREATE TABLE IF NOT EXISTS ops.log_summary (
    log_date   DATE NOT NULL,
    level      TEXT NOT NULL,
    subsystem  TEXT NOT NULL,
    agent_id   TEXT NOT NULL,
    line_count INTEGER NOT NULL,
    latest_at  TIMESTAMPTZ,
    PRIMARY KEY (log_date, level, subsystem, agent_id)
);

CREATE TABLE IF NOT EXISTS ops.sync_runs (
    sync_id           SERIAL PRIMARY KEY,
    synced_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    agents_count      INTEGER NOT NULL,
    sessions_count    INTEGER NOT NULL,
    cron_jobs_count   INTEGER NOT NULL,
    audit_events_count INTEGER NOT NULL,
    boots_count       INTEGER NOT NULL,
    log_lines_scanned INTEGER NOT NULL
);
"""


def _sanitize_text(value: Any, max_len: int = 240) -> str | None:
    if value is None:
        return None
    text = str(value)
    for pat, repl in SECRET_PATTERNS:
        text = pat.sub(repl, text)
    if len(text) > max_len:
        text = text[: max_len - 3] + "..."
    return text


def _ms_to_ts(value: Any) -> dt.datetime | None:
    if value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if num <= 0:
        return None
    if num > 1e11:
        num /= 1000.0
    try:
        return dt.datetime.fromtimestamp(num, tz=dt.timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


def _iso_to_ts(value: Any) -> dt.datetime | None:
    if not value or not isinstance(value, str):
        return None
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _connect_sqlite_ro(path: Path) -> sqlite3.Connection | None:
    if not path.is_file():
        return None
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5.0)
        con.row_factory = sqlite3.Row
        return con
    except sqlite3.Error as exc:
        print(f"Warning: could not open {path} read-only: {exc}", file=sys.stderr)
        return None


def _parse_subsystem(meta_name: Any) -> str:
    if not meta_name:
        return "openclaw"
    raw = str(meta_name).strip()
    if raw.startswith("{"):
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                sub = obj.get("subsystem") or obj.get("module") or obj.get("capability")
                if sub:
                    return str(sub)[:80]
        except json.JSONDecodeError:
            pass
    return raw[:80] if raw else "openclaw"


def collect_snapshot(openclaw_dir: Path) -> dict[str, Any]:
    cfg_path = openclaw_dir / "openclaw.json"
    cfg: dict[str, Any] = {}
    if cfg_path.is_file():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

    defaults = cfg.get("agents", {}).get("defaults", {})
    default_model = (defaults.get("model") or {}).get("primary")
    default_thinking = defaults.get("thinkingDefault")
    default_cwd = defaults.get("cwd")
    entries = cfg.get("agents", {}).get("entries", {}) or {}

    db_sizes: dict[str, int] = {}
    cron_rows: list[tuple[Any, ...]] = []
    audit_rows: list[tuple[Any, ...]] = []
    boot_rows: list[tuple[Any, ...]] = []
    extraction_errors: list[str] = []

    state_db = openclaw_dir / "state" / "openclaw.sqlite"
    if state_db.is_file():
        con = _connect_sqlite_ro(state_db)
        if con is None:
            extraction_errors.append(f"failed to open {state_db}")
        else:
            try:
                try:
                    for row in con.execute("SELECT agent_id, size_bytes FROM agent_databases"):
                        db_sizes[str(row["agent_id"])] = int(row["size_bytes"] or 0)
                except sqlite3.Error as exc:
                    print(f"Warning: failed reading agent_databases from {state_db}: {exc}", file=sys.stderr)
                    extraction_errors.append(f"{state_db}: agent_databases: {exc}")

                try:
                    for row in con.execute(
                        "SELECT job_id, name, declaration_key, owner_agent_id, agent_id, enabled, "
                        "payload_kind, job_json, state_json, updated_at FROM cron_jobs"
                    ):
                        job_obj = json.loads(row["job_json"]) if row["job_json"] else {}
                        state_obj = json.loads(row["state_json"]) if row["state_json"] else {}
                        sched = job_obj.get("schedule") or {}
                        sched_expr = sched.get("expr") or sched.get("kind") or ""
                        cron_rows.append(
                            (
                                str(row["job_id"]),
                                _sanitize_text(row["name"], 160) or "unnamed",
                                _sanitize_text(row["declaration_key"], 160),
                                _sanitize_text(row["agent_id"] or row["owner_agent_id"] or "main", 80),
                                bool(row["enabled"]),
                                _sanitize_text(sched_expr, 80),
                                _sanitize_text(row["payload_kind"], 64),
                                _sanitize_text(state_obj.get("lastRunStatus") or state_obj.get("lastStatus"), 64),
                                int(state_obj["lastDurationMs"]) if state_obj.get("lastDurationMs") is not None else None,
                                int(state_obj.get("consecutiveErrors") or 0),
                                _ms_to_ts(state_obj.get("lastRunAtMs")),
                                _ms_to_ts(state_obj.get("nextRunAtMs")),
                                _ms_to_ts(row["updated_at"]),
                            )
                        )
                except sqlite3.Error as exc:
                    print(f"Error: failed reading cron_jobs from {state_db}: {exc}", file=sys.stderr)
                    extraction_errors.append(f"{state_db}: cron_jobs: {exc}")

                try:
                    for row in con.execute(
                        "SELECT sequence, event_id, occurred_at, kind, action, status, "
                        "error_code, agent_id, tool_name, duration_ms "
                        "FROM audit_events ORDER BY sequence DESC LIMIT 500"
                    ):
                        audit_rows.append(
                            (
                                int(row["sequence"]),
                                _sanitize_text(row["event_id"], 120),
                                _ms_to_ts(row["occurred_at"]),
                                _sanitize_text(row["kind"], 80),
                                _sanitize_text(row["action"], 120),
                                _sanitize_text(row["status"], 64),
                                _sanitize_text(row["error_code"], 80),
                                _sanitize_text(row["agent_id"], 80),
                                _sanitize_text(row["tool_name"], 120),
                                int(row["duration_ms"]) if row["duration_ms"] is not None else None,
                            )
                        )
                except sqlite3.Error as exc:
                    print(f"Error: failed reading audit_events from {state_db}: {exc}", file=sys.stderr)
                    extraction_errors.append(f"{state_db}: audit_events: {exc}")

                try:
                    for row in con.execute(
                        "SELECT boot_id, pid, started_at_ms, completed_at_ms, outcome, reason "
                        "FROM gateway_boot_lifecycle ORDER BY started_at_ms DESC LIMIT 200"
                    ):
                        boot_rows.append(
                            (
                                str(row["boot_id"]),
                                int(row["pid"]) if row["pid"] is not None else None,
                                _ms_to_ts(row["started_at_ms"]),
                                _ms_to_ts(row["completed_at_ms"]),
                                _sanitize_text(row["outcome"] or "running", 64),
                                _sanitize_text(row["reason"], 160),
                            )
                        )
                except sqlite3.Error as exc:
                    print(f"Error: failed reading gateway_boot_lifecycle from {state_db}: {exc}", file=sys.stderr)
                    extraction_errors.append(f"{state_db}: gateway_boot_lifecycle: {exc}")
            finally:
                con.close()

    agent_rows: list[tuple[Any, ...]] = []
    session_map: dict[tuple[str, str], tuple[Any, ...]] = {}

    for agent_id, entry in entries.items():
        if not isinstance(entry, dict):
            continue
        identity = entry.get("identity") or {}
        model_cfg = entry.get("model") or {}
        primary_model = model_cfg.get("primary") if isinstance(model_cfg, dict) else None
        primary_model = primary_model or default_model
        skills = [s for s in (entry.get("skills") or []) if isinstance(s, str)]
        deny = set((entry.get("tools") or {}).get("deny") or [])
        is_oracle = "edit" in deny or "apply_patch" in deny

        agent_db = openclaw_dir / "agents" / agent_id / "agent" / "openclaw-agent.sqlite"
        if agent_id not in db_sizes and agent_db.is_file():
            db_sizes[agent_id] = agent_db.stat().st_size

        sess_count = 0
        tx_events = 0
        if agent_db.is_file():
            acon = _connect_sqlite_ro(agent_db)
            if acon is None:
                extraction_errors.append(f"failed to open {agent_db}")
            else:
                try:
                    model_by_key: dict[str, str | None] = {}
                    try:
                        for wrow in acon.execute(
                            "SELECT session_key, model, model_provider FROM session_windows ORDER BY updated_at DESC"
                        ):
                            sk = str(wrow["session_key"])
                            if sk not in model_by_key:
                                m = wrow["model"]
                                mp = wrow["model_provider"]
                                model_by_key[sk] = f"{mp}/{m}" if (mp and m and "/" not in str(m)) else m
                    except sqlite3.Error as exc:
                        print(f"Warning: failed reading session_windows from {agent_db}: {exc}", file=sys.stderr)

                    try:
                        for srow in acon.execute(
                            "SELECT session_key, current_session_id, status, display_name, "
                            "created_at, updated_at, last_activity_at FROM session_nodes"
                        ):
                            sess_count += 1
                            sk = str(srow["session_key"])
                            safe_sk = _sanitize_text(sk, 180) or sk
                            session_map[(agent_id, safe_sk)] = (
                                agent_id,
                                safe_sk,
                                _sanitize_text(srow["current_session_id"], 120),
                                _sanitize_text(srow["status"] or "active", 64),
                                _sanitize_text(srow["display_name"], 160),
                                _sanitize_text(model_by_key.get(sk) or primary_model, 120),
                                _ms_to_ts(srow["created_at"]),
                                _ms_to_ts(srow["updated_at"]),
                                _ms_to_ts(srow["last_activity_at"]),
                            )
                    except sqlite3.Error as exc:
                        print(f"Error: failed reading session_nodes from {agent_db}: {exc}", file=sys.stderr)
                        extraction_errors.append(f"{agent_db}: session_nodes: {exc}")

                    try:
                        tx_events = int(acon.execute("SELECT COUNT(*) FROM transcript_events").fetchone()[0])
                    except sqlite3.Error as exc:
                        print(f"Error: failed reading transcript_events from {agent_db}: {exc}", file=sys.stderr)
                        extraction_errors.append(f"{agent_db}: transcript_events: {exc}")
                        tx_events = 0
                finally:
                    acon.close()

        agent_rows.append(
            (
                agent_id,
                _sanitize_text(entry.get("name") or identity.get("name") or agent_id, 120) or agent_id,
                _sanitize_text(identity.get("emoji"), 16),
                _sanitize_text(primary_model, 120),
                _sanitize_text(entry.get("thinkingDefault") or default_thinking, 32),
                _sanitize_text(entry.get("cwd") or default_cwd, 200),
                len(skills),
                ",".join(skills),
                is_oracle,
                sess_count,
                tx_events,
                int(db_sizes.get(agent_id, 0)),
            )
        )

    # Aggregate OpenClaw JSONL logs read-only (never store raw tokens or bodies).
    log_counts: dict[tuple[dt.date, str, str, str], int] = defaultdict(int)
    log_latest: dict[tuple[dt.date, str, str, str], dt.datetime] = {}
    scanned_lines = 0
    log_files = sorted(glob.glob(str(openclaw_dir / "logs" / "openclaw-*.log")))
    for log_file in log_files[-7:]:
        fname = os.path.basename(log_file)
        m = re.search(r"(\d{4}-\d{2}-\d{2})", fname)
        fallback_date = dt.date.fromisoformat(m.group(1)) if m else dt.datetime.now(dt.timezone.utc).date()
        try:
            with open(log_file, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    scanned_lines += 1
                    try:
                        rec = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(rec, dict):
                        continue
                    meta = rec.get("_meta") if isinstance(rec.get("_meta"), dict) else {}
                    level = str(meta.get("logLevelName") or "INFO").upper()[:16]
                    subsystem = _parse_subsystem(meta.get("name"))
                    agent_id = _sanitize_text(rec.get("agent_id") or "gateway", 80) or "gateway"
                    ts = _iso_to_ts(meta.get("date") or rec.get("time"))
                    ldate = ts.date() if ts is not None else fallback_date
                    key = (ldate, level, subsystem, agent_id)
                    log_counts[key] += 1
                    if ts is not None and (key not in log_latest or ts > log_latest[key]):
                        log_latest[key] = ts
        except OSError as exc:
            print(f"Warning: could not read {log_file}: {exc}", file=sys.stderr)

    log_summary_rows = [
        (ldate, level, subsystem, agent_id, count, log_latest.get((ldate, level, subsystem, agent_id)))
        for (ldate, level, subsystem, agent_id), count in sorted(log_counts.items())
    ]

    return {
        "agents": agent_rows,
        "sessions": list(session_map.values()),
        "cron_jobs": cron_rows,
        "audit_events": audit_rows,
        "gateway_boots": boot_rows,
        "log_summary": log_summary_rows,
        "log_lines_scanned": scanned_lines,
        "extraction_errors": extraction_errors,
    }


def write_to_postgres(snapshot: dict[str, Any], host: str, port: int, dbname: str, user: str, password: str) -> None:
    if snapshot.get("extraction_errors"):
        raise RuntimeError(
            "Aborting ops.* sync before TRUNCATE due to SQLite extraction errors: "
            + "; ".join(snapshot["extraction_errors"])
        )

    import psycopg2
    from psycopg2.extras import execute_values

    conn = psycopg2.connect(host=host, port=port, dbname=dbname, user=user, password=password)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(DDL_SQL)
                cur.execute(
                    "TRUNCATE TABLE ops.agents, ops.sessions, ops.cron_jobs, "
                    "ops.audit_events, ops.gateway_boots, ops.log_summary;"
                )
                if snapshot["agents"]:
                    execute_values(
                        cur,
                        """
                        INSERT INTO ops.agents (
                            agent_id, name, emoji, primary_model, thinking_default, cwd,
                            skills_count, skills_csv, is_blind_oracle, session_count,
                            transcript_events, db_size_bytes
                        ) VALUES %s
                        """,
                        snapshot["agents"],
                    )
                if snapshot["sessions"]:
                    execute_values(
                        cur,
                        """
                        INSERT INTO ops.sessions (
                            agent_id, session_key, session_id, status, display_name,
                            model, created_at, updated_at, last_activity_at
                        ) VALUES %s
                        """,
                        snapshot["sessions"],
                    )
                if snapshot["cron_jobs"]:
                    execute_values(
                        cur,
                        """
                        INSERT INTO ops.cron_jobs (
                            job_id, name, declaration_key, agent_id, enabled, schedule_expr,
                            payload_kind, last_status, last_duration_ms, consecutive_errors,
                            last_run_at, next_run_at, updated_at
                        ) VALUES %s
                        """,
                        snapshot["cron_jobs"],
                    )
                if snapshot["audit_events"]:
                    execute_values(
                        cur,
                        """
                        INSERT INTO ops.audit_events (
                            sequence, event_id, occurred_at, kind, action, status,
                            error_code, agent_id, tool_name, duration_ms
                        ) VALUES %s
                        """,
                        snapshot["audit_events"],
                    )
                if snapshot["gateway_boots"]:
                    execute_values(
                        cur,
                        """
                        INSERT INTO ops.gateway_boots (
                            boot_id, pid, started_at, completed_at, outcome, reason
                        ) VALUES %s
                        """,
                        snapshot["gateway_boots"],
                    )
                if snapshot["log_summary"]:
                    execute_values(
                        cur,
                        """
                        INSERT INTO ops.log_summary (
                            log_date, level, subsystem, agent_id, line_count, latest_at
                        ) VALUES %s
                        """,
                        snapshot["log_summary"],
                    )
                cur.execute(
                    """
                    INSERT INTO ops.sync_runs (
                        agents_count, sessions_count, cron_jobs_count,
                        audit_events_count, boots_count, log_lines_scanned
                    ) VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        len(snapshot["agents"]),
                        len(snapshot["sessions"]),
                        len(snapshot["cron_jobs"]),
                        len(snapshot["audit_events"]),
                        len(snapshot["gateway_boots"]),
                        snapshot["log_lines_scanned"],
                    ),
                )
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openclaw-dir", type=Path, default=DEFAULT_OPENCLAW_DIR)
    parser.add_argument("--pg-host", default=os.environ.get("PG_HOST", "127.0.0.1"))
    parser.add_argument("--pg-port", type=int, default=int(os.environ.get("PG_PORT", "5432")))
    parser.add_argument("--pg-db", default=os.environ.get("PG_DB", "stochology"))
    parser.add_argument("--pg-user", default=os.environ.get("PG_USER", "stochology"))
    parser.add_argument("--pg-password", default=os.environ.get("PG_PASSWORD", "stochology-dev"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    snapshot = collect_snapshot(args.openclaw_dir)
    summary = {
        "agents": len(snapshot["agents"]),
        "sessions": len(snapshot["sessions"]),
        "cron_jobs": len(snapshot["cron_jobs"]),
        "audit_events": len(snapshot["audit_events"]),
        "gateway_boots": len(snapshot["gateway_boots"]),
        "log_summary_buckets": len(snapshot["log_summary"]),
        "log_lines_scanned": snapshot["log_lines_scanned"],
        "extraction_errors": snapshot["extraction_errors"],
    }

    if args.dry_run:
        print(json.dumps(summary, indent=2))
        return 1 if snapshot["extraction_errors"] else 0

    if snapshot["extraction_errors"]:
        print(
            "Error: aborting TRUNCATE TABLE ops.* because core SQLite extractions failed: "
            + "; ".join(snapshot["extraction_errors"]),
            file=sys.stderr,
        )
        return 1

    write_to_postgres(
        snapshot,
        host=args.pg_host,
        port=args.pg_port,
        dbname=args.pg_db,
        user=args.pg_user,
        password=args.pg_password,
    )
    print(f"Synced OpenClaw ops.* telemetry into PostgreSQL ({args.pg_host}:{args.pg_port}/{args.pg_db}): {json.dumps(summary)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
