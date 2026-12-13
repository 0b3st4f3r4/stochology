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
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parents[1]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from helm._common import add_pg_args, connect_pg, open_sqlite_readonly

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
    agent_id          TEXT NOT NULL,
    session_key       TEXT NOT NULL,
    session_id        TEXT,
    status            TEXT,
    display_name      TEXT,
    model             TEXT,
    model_provider    TEXT,
    input_tokens      BIGINT NOT NULL DEFAULT 0,
    output_tokens     BIGINT NOT NULL DEFAULT 0,
    total_tokens      BIGINT NOT NULL DEFAULT 0,
    cache_read_tokens BIGINT NOT NULL DEFAULT 0,
    estimated_cost_usd DOUBLE PRECISION NOT NULL DEFAULT 0,
    runtime_ms        BIGINT,
    created_at        TIMESTAMPTZ,
    updated_at        TIMESTAMPTZ,
    last_activity_at  TIMESTAMPTZ,
    PRIMARY KEY (agent_id, session_key)
);

ALTER TABLE ops.sessions ADD COLUMN IF NOT EXISTS model_provider TEXT;
ALTER TABLE ops.sessions ADD COLUMN IF NOT EXISTS input_tokens BIGINT NOT NULL DEFAULT 0;
ALTER TABLE ops.sessions ADD COLUMN IF NOT EXISTS output_tokens BIGINT NOT NULL DEFAULT 0;
ALTER TABLE ops.sessions ADD COLUMN IF NOT EXISTS total_tokens BIGINT NOT NULL DEFAULT 0;
ALTER TABLE ops.sessions ADD COLUMN IF NOT EXISTS cache_read_tokens BIGINT NOT NULL DEFAULT 0;
ALTER TABLE ops.sessions ADD COLUMN IF NOT EXISTS estimated_cost_usd DOUBLE PRECISION NOT NULL DEFAULT 0;
ALTER TABLE ops.sessions ADD COLUMN IF NOT EXISTS runtime_ms BIGINT;

CREATE TABLE IF NOT EXISTS ops.provider_usage (
    provider           TEXT NOT NULL,
    model              TEXT NOT NULL,
    sessions_count     INTEGER NOT NULL DEFAULT 0,
    input_tokens       BIGINT NOT NULL DEFAULT 0,
    output_tokens      BIGINT NOT NULL DEFAULT 0,
    total_tokens       BIGINT NOT NULL DEFAULT 0,
    cache_read_tokens  BIGINT NOT NULL DEFAULT 0,
    estimated_cost_usd DOUBLE PRECISION NOT NULL DEFAULT 0,
    total_runtime_ms   BIGINT NOT NULL DEFAULT 0,
    aborted_runs       INTEGER NOT NULL DEFAULT 0,
    last_used_at       TIMESTAMPTZ,
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (provider, model)
);

CREATE TABLE IF NOT EXISTS ops.provider_quotas (
    provider        TEXT NOT NULL,
    window_label    TEXT NOT NULL,
    display_name    TEXT NOT NULL,
    used_percent    DOUBLE PRECISION,
    reset_at        TIMESTAMPTZ,
    billing_summary TEXT,
    source          TEXT NOT NULL,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (provider, window_label)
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


def _safe_int(value: Any, default: int = 0) -> int:
    if value is None or isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_nullable_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _safe_float(value: Any, default: float = 0.0) -> float:
    if value is None or isinstance(value, bool):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _split_provider_model(raw_model: str | None, raw_provider: str | None) -> tuple[str, str]:
    prov = (raw_provider or "").strip()
    mod = (raw_model or "").strip()
    if mod and "/" in mod:
        head, _ = mod.split("/", 1)
        if not prov:
            prov = head
    elif prov and mod:
        mod = f"{prov}/{mod}"
    return (prov or "unknown", mod or "unknown")


def _connect_sqlite_ro(path: Path) -> sqlite3.Connection | None:
    if not path.is_file():
        return None
    try:
        return open_sqlite_readonly(
            path,
            fallback_immutable=False,
            row_factory=sqlite3.Row,
            timeout=5.0,
        )
    except sqlite3.Error as exc:
        print(f"Warning: could not open {path} read-only: {exc}", file=sys.stderr)
        return None


def _fetch_sqlite_rows(
    con: sqlite3.Connection,
    db_path: Path,
    table: str,
    sql: str,
    errors: list[str],
    *,
    fatal: bool = True,
) -> list[sqlite3.Row]:
    try:
        return con.execute(sql).fetchall()
    except sqlite3.Error as exc:
        level = "Error" if fatal else "Warning"
        print(f"{level}: failed reading {table} from {db_path}: {exc}", file=sys.stderr)
        if fatal:
            errors.append(f"{db_path}: {table}: {exc}")
        return []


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


def _collect_provider_quotas(
    cfg: dict[str, Any],
    usage_rows: list[tuple[Any, ...]],
    *,
    include_live_usage: bool = True,
) -> list[tuple[Any, ...]]:
    display_names = {
        "google": "Google AI Ultra",
        "openai": "OpenAI Codex",
        "xai": "SuperGrok",
        "openrouter": "OpenRouter",
    }
    quota_rows: list[tuple[Any, ...]] = []
    seen_providers: set[str] = set()

    if include_live_usage:
        try:
            proc = subprocess.run(
                ["openclaw", "status", "--usage", "--json"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                payload = json.loads(proc.stdout)
                providers = (
                    payload.get("usage", {}).get("providers", [])
                    if isinstance(payload, dict)
                    else []
                )
                for p in providers:
                    if not isinstance(p, dict):
                        continue
                    prov = _sanitize_text(p.get("provider"), 64)
                    if not prov:
                        continue
                    seen_providers.add(prov)
                    dname = _sanitize_text(p.get("displayName") or display_names.get(prov) or prov, 80) or prov
                    parts: list[str] = []
                    for b in p.get("billing") or []:
                        if not isinstance(b, dict):
                            continue
                        lbl = _sanitize_text(b.get("label") or b.get("type"), 40)
                        unit = _sanitize_text(b.get("unit"), 12) or ""
                        if "used" in b and "limit" in b:
                            parts.append(f"{lbl}={_safe_float(b.get('used')):.2f}/{_safe_float(b.get('limit')):.2f} {unit}".strip())
                        elif "amount" in b:
                            parts.append(f"{lbl}={_safe_float(b.get('amount')):.2f} {unit}".strip())
                    if p.get("summary"):
                        parts.append(_sanitize_text(p.get("summary"), 120) or "")
                    billing_summary = _sanitize_text("; ".join(x for x in parts if x), 240)
                    windows = [w for w in (p.get("windows") or []) if isinstance(w, dict)]
                    if not windows:
                        quota_rows.append((prov, "billing", dname, None, None, billing_summary, "openclaw_status"))
                    else:
                        for w in windows:
                            wlabel = _sanitize_text(w.get("label") or "window", 64) or "window"
                            used_pct = _safe_float(w.get("usedPercent")) if w.get("usedPercent") is not None else None
                            reset_at = _ms_to_ts(w.get("resetAt"))
                            quota_rows.append((prov, wlabel, dname, used_pct, reset_at, billing_summary, "openclaw_status"))
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError, ValueError, TypeError):
            pass

    agg_by_prov: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for row in usage_rows:
        prov = str(row[0])
        agg_by_prov[prov][0] += int(row[2])  # sessions_count
        agg_by_prov[prov][1] += int(row[5])  # total_tokens
        agg_by_prov[prov][2] += int(row[9])  # aborted_runs

    plugins_entries = cfg.get("plugins", {}).get("entries", {}) if isinstance(cfg.get("plugins"), dict) else {}
    configured_provs = {
        prov
        for prov in ("google", "openai", "xai", "openrouter")
        if isinstance(plugins_entries.get(prov), dict) and plugins_entries[prov].get("enabled")
    }
    for prov in sorted((configured_provs | set(agg_by_prov.keys())) - seen_providers):
        if prov == "unknown":
            continue
        sess, toks, aborts = agg_by_prov.get(prov, [0, 0, 0])
        quota_rows.append(
            (
                prov,
                "subscription_local",
                display_names.get(prov, prov),
                None,
                None,
                f"sessions={sess}, tokens={toks}, aborts={aborts}",
                "local_telemetry",
            )
        )
    return quota_rows


def collect_snapshot(openclaw_dir: Path, *, include_live_usage: bool = True) -> dict[str, Any]:
    cfg_path = openclaw_dir / "openclaw.json"
    cfg: dict[str, Any] = {}
    if cfg_path.is_file():
        loaded_cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        if isinstance(loaded_cfg, dict):
            cfg = loaded_cfg

    agents_cfg = cfg.get("agents") if isinstance(cfg.get("agents"), dict) else {}
    defaults = agents_cfg.get("defaults") if isinstance(agents_cfg.get("defaults"), dict) else {}
    default_model_cfg = defaults.get("model")
    default_model = default_model_cfg.get("primary") if isinstance(default_model_cfg, dict) else None
    default_thinking = defaults.get("thinkingDefault")
    default_cwd = defaults.get("cwd")
    raw_entries = agents_cfg.get("entries")
    entries = raw_entries if isinstance(raw_entries, dict) else {}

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
                for row in _fetch_sqlite_rows(
                    con, state_db, "agent_databases",
                    "SELECT agent_id, size_bytes FROM agent_databases",
                    extraction_errors, fatal=False,
                ):
                    db_sizes[str(row["agent_id"])] = int(row["size_bytes"] or 0)

                for row in _fetch_sqlite_rows(
                    con, state_db, "cron_jobs",
                    "SELECT job_id, name, declaration_key, owner_agent_id, agent_id, enabled, "
                    "payload_kind, job_json, state_json, updated_at FROM cron_jobs",
                    extraction_errors,
                ):
                    raw_job = json.loads(row["job_json"]) if row["job_json"] else {}
                    raw_state = json.loads(row["state_json"]) if row["state_json"] else {}
                    job_obj = raw_job if isinstance(raw_job, dict) else {}
                    state_obj = raw_state if isinstance(raw_state, dict) else {}
                    sched_raw = job_obj.get("schedule")
                    sched = sched_raw if isinstance(sched_raw, dict) else {}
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

                for row in _fetch_sqlite_rows(
                    con, state_db, "audit_events",
                    "SELECT sequence, event_id, occurred_at, kind, action, status, "
                    "error_code, agent_id, tool_name, duration_ms "
                    "FROM audit_events ORDER BY sequence DESC LIMIT 500",
                    extraction_errors,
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

                for row in _fetch_sqlite_rows(
                    con, state_db, "gateway_boot_lifecycle",
                    "SELECT boot_id, pid, started_at_ms, completed_at_ms, outcome, reason "
                    "FROM gateway_boot_lifecycle ORDER BY started_at_ms DESC LIMIT 200",
                    extraction_errors,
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
            finally:
                con.close()

    agent_rows: list[tuple[Any, ...]] = []
    session_map: dict[tuple[str, str], tuple[Any, ...]] = {}
    provider_usage_acc: dict[tuple[str, str], dict[str, Any]] = {}

    for agent_id, entry in entries.items():
        if not isinstance(entry, dict):
            continue
        identity_raw = entry.get("identity")
        identity = identity_raw if isinstance(identity_raw, dict) else {}
        model_cfg = entry.get("model")
        primary_model = model_cfg.get("primary") if isinstance(model_cfg, dict) else None
        primary_model = primary_model or default_model
        skills = [s for s in (entry.get("skills") or []) if isinstance(s, str)]
        tools_raw = entry.get("tools")
        tools_cfg = tools_raw if isinstance(tools_raw, dict) else {}
        deny = set(tools_cfg.get("deny") or [])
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
                    for wrow in _fetch_sqlite_rows(
                        acon, agent_db, "session_windows",
                        "SELECT session_key, model, model_provider FROM session_windows ORDER BY updated_at DESC",
                        extraction_errors, fatal=False,
                    ):
                        sk = str(wrow["session_key"])
                        if sk not in model_by_key:
                            m = wrow["model"]
                            mp = wrow["model_provider"]
                            model_by_key[sk] = f"{mp}/{m}" if (mp and m and "/" not in str(m)) else m

                    sn_cols = {
                        str(r[1])
                        for r in _fetch_sqlite_rows(
                            acon, agent_db, "pragma_session_nodes",
                            "PRAGMA table_info(session_nodes)",
                            extraction_errors, fatal=False,
                        )
                    }
                    entry_expr = "entry_json" if "entry_json" in sn_cols else "NULL AS entry_json"
                    for srow in _fetch_sqlite_rows(
                        acon, agent_db, "session_nodes",
                        "SELECT session_key, current_session_id, status, display_name, "
                        f"created_at, updated_at, last_activity_at, {entry_expr} FROM session_nodes",
                        extraction_errors,
                    ):
                        sess_count += 1
                        sk = str(srow["session_key"])
                        safe_sk = _sanitize_text(sk, 180) or sk
                        entry_obj: dict[str, Any] = {}
                        raw_ej = srow["entry_json"]
                        if isinstance(raw_ej, str) and raw_ej.strip():
                            try:
                                parsed_ej = json.loads(raw_ej)
                                if isinstance(parsed_ej, dict):
                                    entry_obj = parsed_ej
                            except json.JSONDecodeError:
                                pass

                        # Do not attribute historical sessions lacking a recorded model to the agent's current primary_model.
                        raw_model = model_by_key.get(sk) or entry_obj.get("model")
                        prov_id, full_model = _split_provider_model(
                            str(raw_model) if raw_model else None,
                            str(entry_obj.get("modelProvider")) if entry_obj.get("modelProvider") else None,
                        )
                        in_tok = _safe_int(entry_obj.get("inputTokens"))
                        out_tok = _safe_int(entry_obj.get("outputTokens"))
                        tot_tok = _safe_int(entry_obj.get("totalTokens"))
                        cache_tok = _safe_int(entry_obj.get("cacheRead"))
                        cost_usd = _safe_float(entry_obj.get("estimatedCostUsd"))
                        run_ms = _safe_nullable_int(entry_obj.get("runtimeMs"))
                        aborted = 1 if entry_obj.get("abortedLastRun") else 0
                        created_ts = _ms_to_ts(srow["created_at"])
                        updated_ts = _ms_to_ts(srow["updated_at"])
                        last_act_ts = _ms_to_ts(srow["last_activity_at"])

                        session_map[(agent_id, safe_sk)] = (
                            agent_id,
                            safe_sk,
                            _sanitize_text(srow["current_session_id"], 120),
                            _sanitize_text(srow["status"] or "active", 64),
                            _sanitize_text(srow["display_name"], 160),
                            _sanitize_text(full_model, 120),
                            _sanitize_text(prov_id, 64),
                            in_tok,
                            out_tok,
                            tot_tok,
                            cache_tok,
                            cost_usd,
                            run_ms,
                            created_ts,
                            updated_ts,
                            last_act_ts,
                        )

                        ukey = (prov_id[:64], full_model[:120])
                        acc = provider_usage_acc.get(ukey)
                        if acc is None:
                            acc = {
                                "sessions_count": 0,
                                "input_tokens": 0,
                                "output_tokens": 0,
                                "total_tokens": 0,
                                "cache_read_tokens": 0,
                                "estimated_cost_usd": 0.0,
                                "total_runtime_ms": 0,
                                "aborted_runs": 0,
                                "last_used_at": None,
                            }
                            provider_usage_acc[ukey] = acc
                        acc["sessions_count"] += 1
                        acc["input_tokens"] += in_tok
                        acc["output_tokens"] += out_tok
                        acc["total_tokens"] += tot_tok
                        acc["cache_read_tokens"] += cache_tok
                        acc["estimated_cost_usd"] += cost_usd
                        if run_ms is not None and run_ms > 0:
                            acc["total_runtime_ms"] += run_ms
                        acc["aborted_runs"] += aborted
                        cand_ts = last_act_ts or updated_ts
                        if cand_ts is not None and (acc["last_used_at"] is None or cand_ts > acc["last_used_at"]):
                            acc["last_used_at"] = cand_ts

                    cnt_rows = _fetch_sqlite_rows(
                        acon, agent_db, "transcript_events",
                        "SELECT COUNT(*) FROM transcript_events",
                        extraction_errors,
                    )
                    tx_events = int(cnt_rows[0][0]) if cnt_rows else 0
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

    provider_usage_rows = [
        (
            prov,
            mod,
            acc["sessions_count"],
            acc["input_tokens"],
            acc["output_tokens"],
            acc["total_tokens"],
            acc["cache_read_tokens"],
            round(acc["estimated_cost_usd"], 8),
            acc["total_runtime_ms"],
            acc["aborted_runs"],
            acc["last_used_at"],
        )
        for (prov, mod), acc in sorted(provider_usage_acc.items())
    ]
    provider_quota_rows = _collect_provider_quotas(
        cfg, provider_usage_rows, include_live_usage=include_live_usage
    )

    return {
        "agents": agent_rows,
        "sessions": list(session_map.values()),
        "provider_usage": provider_usage_rows,
        "provider_quotas": provider_quota_rows,
        "cron_jobs": cron_rows,
        "audit_events": audit_rows,
        "gateway_boots": boot_rows,
        "log_summary": log_summary_rows,
        "log_lines_scanned": scanned_lines,
        "extraction_errors": extraction_errors,
    }


_OPS_INSERT_SPECS: tuple[tuple[str, str, str], ...] = (
    (
        "agents",
        "ops.agents",
        (
            "agent_id, name, emoji, primary_model, thinking_default, cwd, "
            "skills_count, skills_csv, is_blind_oracle, session_count, transcript_events, db_size_bytes"
        ),
    ),
    (
        "sessions",
        "ops.sessions",
        (
            "agent_id, session_key, session_id, status, display_name, "
            "model, model_provider, input_tokens, output_tokens, total_tokens, "
            "cache_read_tokens, estimated_cost_usd, runtime_ms, "
            "created_at, updated_at, last_activity_at"
        ),
    ),
    (
        "provider_usage",
        "ops.provider_usage",
        (
            "provider, model, sessions_count, input_tokens, output_tokens, "
            "total_tokens, cache_read_tokens, estimated_cost_usd, "
            "total_runtime_ms, aborted_runs, last_used_at"
        ),
    ),
    (
        "provider_quotas",
        "ops.provider_quotas",
        (
            "provider, window_label, display_name, used_percent, reset_at, "
            "billing_summary, source"
        ),
    ),
    (
        "cron_jobs",
        "ops.cron_jobs",
        (
            "job_id, name, declaration_key, agent_id, enabled, schedule_expr, "
            "payload_kind, last_status, last_duration_ms, consecutive_errors, "
            "last_run_at, next_run_at, updated_at"
        ),
    ),
    (
        "audit_events",
        "ops.audit_events",
        (
            "sequence, event_id, occurred_at, kind, action, status, "
            "error_code, agent_id, tool_name, duration_ms"
        ),
    ),
    ("gateway_boots", "ops.gateway_boots", "boot_id, pid, started_at, completed_at, outcome, reason"),
    ("log_summary", "ops.log_summary", "log_date, level, subsystem, agent_id, line_count, latest_at"),
)


def write_to_postgres(snapshot: dict[str, Any], host: str, port: int, dbname: str, user: str, password: str) -> None:
    if snapshot.get("extraction_errors"):
        raise RuntimeError(
            "Aborting ops.* sync before TRUNCATE due to SQLite extraction errors: "
            + "; ".join(snapshot["extraction_errors"])
        )

    from psycopg2.extras import execute_values

    conn = connect_pg(host, port, dbname, user, password)
    try:
        with conn, conn.cursor() as cur:
            cur.execute(DDL_SQL)
            cur.execute(
                "TRUNCATE TABLE ops.agents, ops.sessions, ops.provider_usage, ops.provider_quotas, "
                "ops.cron_jobs, ops.audit_events, ops.gateway_boots, ops.log_summary;"
            )
            for key, table, cols in _OPS_INSERT_SPECS:
                if snapshot[key]:
                    execute_values(cur, f"INSERT INTO {table} ({cols}) VALUES %s", snapshot[key])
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
    add_pg_args(parser)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-live-usage", action="store_true")
    args = parser.parse_args()

    snapshot = collect_snapshot(args.openclaw_dir, include_live_usage=not args.no_live_usage)
    summary = {
        "agents": len(snapshot["agents"]),
        "sessions": len(snapshot["sessions"]),
        "provider_usage": len(snapshot["provider_usage"]),
        "provider_quotas": len(snapshot["provider_quotas"]),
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

    try:
        write_to_postgres(
            snapshot,
            host=args.pg_host,
            port=args.pg_port,
            dbname=args.pg_db,
            user=args.pg_user,
            password=args.pg_password,
        )
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Synced OpenClaw ops.* telemetry into PostgreSQL ({args.pg_host}:{args.pg_port}/{args.pg_db}): {json.dumps(summary)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
