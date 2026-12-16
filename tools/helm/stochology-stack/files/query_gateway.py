#!/usr/bin/env python3
"""Stochology Federated Multi-Source Lakehouse Query Gateway & Data Catalog Server.

Exposes strictly read-only federated SQL (DuckDB over Lakehouse Parquet/DuckDB,
live PostgreSQL + pgvector, and Review Blackboard SQLite), a machine-readable
Data Catalog + OpenAPI 3.1 spec, and an offline-capable Interactive HTML Data
Catalog & Query Playground.
"""

from __future__ import annotations

import base64
import contextlib
import datetime as dt
import decimal
import json
import math
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import duckdb


def _env_bool(name: str, default: bool = True) -> bool:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


GATEWAY_HOST = os.environ.get("GATEWAY_HOST", "0.0.0.0")
GATEWAY_PORT = int(os.environ.get("GATEWAY_PORT", "8088"))
LAKEHOUSE_DIR = Path(os.environ.get("LAKEHOUSE_DIR", "/lakehouse"))
REVIEW_BLACKBOARD_DIR = Path(os.environ.get("REVIEW_BLACKBOARD_DIR", "/review-blackboard"))
DUCKDB_EXTENSION_DIR = os.environ.get("DUCKDB_EXTENSION_DIR", "")
POSTGRES_ENABLED = _env_bool("POSTGRES_ENABLED", True)
POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "stochology-postgres")
POSTGRES_PORT = os.environ.get("POSTGRES_PORT", "5432")
POSTGRES_DB = os.environ.get("POSTGRES_DB", "stochology")
POSTGRES_USER = os.environ.get("POSTGRES_USER", "stochology")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "")
LOKI_ENABLED = _env_bool("LOKI_ENABLED", True)
LOKI_URL = os.environ.get("LOKI_URL", "http://stochology-loki:3100")
PROMETHEUS_ENABLED = _env_bool("PROMETHEUS_ENABLED", True)
METRICS_BACKEND = os.environ.get("METRICS_BACKEND", "victoriametrics").strip().lower()
PROMETHEUS_URL = os.environ.get("PROMETHEUS_URL", "http://stochology-prometheus:9090")
GRAFANA_ENABLED = _env_bool("GRAFANA_ENABLED", True)
GRAFANA_URL = os.environ.get("GRAFANA_URL", "http://stochology-grafana:3000")
OPENCLAW_ENABLED = _env_bool("OPENCLAW_ENABLED", True)
OPENCLAW_URL = os.environ.get("OPENCLAW_URL", "http://stochology-openclaw:18789")

MAX_BODY_BYTES = 262_144
DEFAULT_ROW_LIMIT = 500
MAX_ROW_LIMIT = 5000
DUCKDB_MEMORY_LIMIT = os.environ.get("DUCKDB_MEMORY_LIMIT", "512MB")
DUCKDB_THREADS = max(1, int(os.environ.get("DUCKDB_THREADS", "2")))
QUERY_TIMEOUT_SECONDS = float(os.environ.get("QUERY_TIMEOUT_SECONDS", "10.0"))
GATEWAY_MAX_CONCURRENT = max(1, int(os.environ.get("GATEWAY_MAX_CONCURRENT", "16")))
PROBE_CACHE_TTL_SECONDS = float(os.environ.get("PROBE_CACHE_TTL_SECONDS", "5.0"))
CATALOGS_CACHE_TTL_SECONDS = float(os.environ.get("CATALOGS_CACHE_TTL_SECONDS", "15.0"))
DIGEST_CACHE_TTL_SECONDS = float(os.environ.get("DIGEST_CACHE_TTL_SECONDS", "15.0"))
DEFAULT_CORS_ORIGINS = "http://127.0.0.1:*,http://localhost:*,http://catalog.stochology.local"

_HANDLER_SEMAPHORE = threading.BoundedSemaphore(GATEWAY_MAX_CONCURRENT)


def _resolve_cors_pattern(origin: str, pattern: str) -> str | None:
    if "\r" in origin or "\n" in origin:
        return None
    orig = origin.strip().rstrip("/")
    pat = pattern.strip().rstrip("/")
    if not orig or not pat:
        return None
    if pat.endswith(":*"):
        prefix = pat[:-2]
        if orig == prefix:
            return prefix
        if orig.startswith(prefix + ":"):
            port_part = orig[len(prefix) + 1 :]
            if port_part.isascii() and port_part.isdigit():
                port_num = int(port_part)
                if 1 <= port_num <= 65535:
                    return f"{prefix}:{port_num}"
        return None
    return pat if orig == pat else None


def _match_cors_pattern(origin: str, pattern: str) -> bool:
    return _resolve_cors_pattern(origin, pattern) is not None


def resolve_allowed_cors_origin(origin: str) -> str | None:
    """Return a canonical allowlist origin string when Origin matches CORS allowlist."""
    raw_allowlist = os.environ.get("QUERY_GATEWAY_CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
    for pat in raw_allowlist.split(","):
        if pat.strip():
            resolved = _resolve_cors_pattern(origin, pat)
            if resolved is not None:
                return resolved
    return None


def is_allowed_cors_origin(origin: str) -> bool:
    """Return True when Origin matches the configured local/loopback CORS allowlist."""
    return resolve_allowed_cors_origin(origin) is not None

_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

# --- Read-only query guards ---

_SQL_ALLOWED_STARTS = (
    "SELECT",
    "WITH",
    "SHOW",
    "DESCRIBE",
    "DESC",
    "EXPLAIN",
    "SUMMARIZE",
    "VALUES",
    "FROM",
    "TABLE",
)

_SQL_FORBIDDEN_RE = re.compile(
    r"\b("
    r"INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|REPLACE|MERGE|"
    r"ATTACH|DETACH|COPY|EXPORT|IMPORT|PRAGMA|SET|CALL|LOAD|INSTALL|"
    r"CHECKPOINT|VACUUM|GRANT|REVOKE|BEGIN|COMMIT|ROLLBACK|EXECUTE|"
    r"PREPARE|FORCE|PIVOT_WIDER|USE"
    r")\b",
    re.IGNORECASE,
)

_SQL_FORBIDDEN_FUNCS_RE = re.compile(
    r"\b("
    r"duckdb_databases|duckdb_secrets|duckdb_settings|duckdb_variables|"
    r"current_setting|getenv|read_text|read_blob|glob|list_files|"
    r"pragma_[a-z0-9_]+|postgres_[a-z0-9_]+|sqlite_[a-z0-9_]+"
    r")\s*\(",
    re.IGNORECASE,
)


def _strip_sql_comments_and_strings(text: str) -> str:
    """Strip SQL comments and string literals using DuckDB/ANSI SQL lexical rules.

    - Standard single-quoted strings `'...'` escape only via `''` (NEVER `\\'`).
    - Postgres-style `E'...'` strings handle backslash escapes.
    - Dollar-quoted strings `$tag$...$tag$` are stripped cleanly.
    - Nested block comments `/* /* ... */ */` are balanced.
    - Double-quoted identifiers `"..."` are unquoted (kept as identifier text)
      so forbidden function names cannot hide behind quotes.
    """
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        # Line comment --
        if text[i : i + 2] == "--":
            while i < n and text[i] != "\n":
                i += 1
            out.append(" ")
        # Nested block comment /* ... */
        elif text[i : i + 2] == "/*":
            depth = 1
            i += 2
            while i < n and depth > 0:
                if text[i : i + 2] == "/*":
                    depth += 1
                    i += 2
                elif text[i : i + 2] == "*/":
                    depth -= 1
                    i += 2
                else:
                    i += 1
            out.append(" ")
        # Escape string literal E'...' / e'...'
        elif ch in ("e", "E") and i + 1 < n and text[i + 1] == "'" and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] == "_")):
            i += 2
            while i < n:
                if text[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if text[i] == "'":
                    if i + 1 < n and text[i + 1] == "'":
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            out.append(" ")
        # Standard SQL single-quoted string '...' (backslash is literal!)
        elif ch == "'":
            i += 1
            while i < n:
                if text[i] == "'":
                    if i + 1 < n and text[i + 1] == "'":
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            out.append(" ")
        # Dollar-quoted string $tag$...$tag$
        elif ch == "$":
            m = re.match(r"\$[A-Za-z_0-9]*\$", text[i:])
            if m:
                tag = m.group(0)
                end_pos = text.find(tag, i + len(tag))
                i = (end_pos + len(tag)) if end_pos != -1 else n
                out.append(" ")
            else:
                out.append(ch)
                i += 1
        # Double-quoted SQL identifier: unquote so quoted function names are still scanned
        elif ch == '"':
            i += 1
            ident: list[str] = []
            while i < n:
                if text[i] == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        ident.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                ident.append(text[i])
                i += 1
            out.append(" " + "".join(ident) + " ")
        else:
            out.append(ch)
            i += 1
    return "".join(out)


_SQL_ALLOWED_STMT_TYPES = {
    duckdb.StatementType.SELECT,
    duckdb.StatementType.EXPLAIN,
}


def validate_readonly_sql(sql: str, con: duckdb.DuckDBPyConnection | None = None) -> str:
    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("SQL query must be a non-empty string.")

    # Layer 1: DuckDB's real C++ SQL parser guarantees single read-only statement.
    parse_con = con if con is not None else duckdb.connect(":memory:")
    try:
        try:
            stmts = parse_con.extract_statements(sql)
        except duckdb.Error as exc:
            raise ValueError(f"Invalid SQL syntax: {_sanitize_error(str(exc))}") from exc
        if len(stmts) != 1:
            raise ValueError("Exactly one read-only SQL statement is permitted per request.")
        if stmts[0].type not in _SQL_ALLOWED_STMT_TYPES:
            raise ValueError(
                f"Only read-only SELECT/EXPLAIN SQL statements are allowed; got '{stmts[0].type.name}'."
            )
    finally:
        if con is None:
            parse_con.close()

    # Layer 2: Lexical scan rejects PRAGMAs rewritten as SELECT and internal/escape functions.
    cleaned = _strip_sql_comments_and_strings(sql).strip()
    if not cleaned:
        raise ValueError("SQL query contains no executable statement.")
    body = cleaned.rstrip(";").strip()
    if ";" in body:
        raise ValueError("Multiple SQL statements are not permitted in read-only gateway.")
    first_token = re.split(r"\s+|\(", body, maxsplit=1)[0].upper()
    if first_token not in _SQL_ALLOWED_STARTS:
        raise ValueError(
            f"Only read-only SQL statements ({', '.join(_SQL_ALLOWED_STARTS)}) are allowed; got '{first_token}'."
        )
    match = _SQL_FORBIDDEN_RE.search(body)
    if match:
        raise ValueError(f"Forbidden write/DDL/admin SQL keyword detected: '{match.group(1).upper()}'.")
    fn_match = _SQL_FORBIDDEN_FUNCS_RE.search(body)
    if fn_match:
        raise ValueError(f"Forbidden internal or filesystem SQL function detected: '{fn_match.group(1)}'.")
    return sql.strip().rstrip(";")


def _sanitize_error(msg: str) -> str:
    sanitized = str(msg)
    for secret in (POSTGRES_PASSWORD,):
        if secret and len(secret) >= 3:
            sanitized = sanitized.replace(secret, "[REDACTED]")
    return sanitized


def _json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, str):
        return _sanitize_error(value)
    if isinstance(value, float):
        return None if (math.isnan(value) or math.isinf(value)) else value
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return base64.b64encode(bytes(value)).decode("ascii")
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(v) for v in value]
    return _sanitize_error(str(value))


def _sql_quote(val: str) -> str:
    return "'" + val.replace("'", "''") + "'"


def open_federated_connection(
    *,
    lock_sandbox: bool = True,
    memory_limit: str | None = None,
    threads: int | None = None,
) -> tuple[duckdb.DuckDBPyConnection, dict[str, dict[str, Any]]]:
    """Create a fresh in-memory DuckDB connection with all read-only catalogs attached and sandboxed."""
    con = duckdb.connect(":memory:")
    if DUCKDB_EXTENSION_DIR:
        con.execute(f"SET extension_directory = {_sql_quote(DUCKDB_EXTENSION_DIR)}")
    if memory_limit:
        con.execute(f"SET memory_limit = {_sql_quote(memory_limit)}")
    if threads is not None:
        con.execute(f"SET threads = {max(1, int(threads))}")

    status: dict[str, dict[str, Any]] = {}
    allowed_paths: list[str] = []

    # 1. Lakehouse DuckDB catalog
    lh_path = LAKEHOUSE_DIR / "catalog.duckdb"
    if lh_path.is_file():
        try:
            con.execute(f"ATTACH {_sql_quote(str(lh_path))} AS lh (READ_ONLY)")
            allowed_paths.append(str(lh_path))
            status["lh"] = {"attached": True, "kind": "duckdb", "mode": "READ_ONLY", "source": str(lh_path)}
        except duckdb.Error as exc:
            status["lh"] = {"attached": False, "kind": "duckdb", "error": _sanitize_error(str(exc))}
    else:
        status["lh"] = {"attached": False, "kind": "duckdb", "error": f"{lh_path} not found"}

    # 2. Live PostgreSQL via DuckDB postgres extension using a SECRET (password never enters duckdb_databases())
    if POSTGRES_ENABLED and POSTGRES_HOST and POSTGRES_DB and POSTGRES_USER:
        try:
            con.execute("LOAD postgres")
            pg_port_int = int(POSTGRES_PORT)
            con.execute(
                f"CREATE SECRET pg_ro ("
                f"TYPE POSTGRES, "
                f"HOST {_sql_quote(POSTGRES_HOST)}, "
                f"PORT {pg_port_int}, "
                f"DATABASE {_sql_quote(POSTGRES_DB)}, "
                f"USER {_sql_quote(POSTGRES_USER)}, "
                f"PASSWORD {_sql_quote(POSTGRES_PASSWORD)}"
                f")"
            )
            con.execute("ATTACH '' AS pg (TYPE POSTGRES, SECRET pg_ro, READ_ONLY)")
            status["pg"] = {
                "attached": True,
                "kind": "postgres",
                "mode": "READ_ONLY",
                "source": f"{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}",
            }
        except (duckdb.Error, ValueError) as exc:
            status["pg"] = {"attached": False, "kind": "postgres", "error": _sanitize_error(str(exc))}
    else:
        status["pg"] = {"attached": False, "kind": "postgres", "error": "PostgreSQL environment not configured"}

    # 3. Optional Review Blackboard SQLite
    bb_path = REVIEW_BLACKBOARD_DIR / "book_review.sqlite"
    if bb_path.is_file():
        try:
            con.execute("LOAD sqlite")
            try:
                con.execute(f"ATTACH {_sql_quote(str(bb_path))} AS review (TYPE SQLITE, READ_ONLY)")
            except duckdb.Error:
                # On read-only mounts of WAL-mode SQLite files, immutable URI avoids -shm creation.
                con.execute(f"ATTACH {_sql_quote(f'file:{bb_path}?immutable=1')} AS review (TYPE SQLITE, READ_ONLY)")
            allowed_paths.append(str(bb_path))
            status["review"] = {"attached": True, "kind": "sqlite", "mode": "READ_ONLY", "source": str(bb_path)}
        except duckdb.Error as exc:
            status["review"] = {"attached": False, "kind": "sqlite", "error": _sanitize_error(str(exc))}
    else:
        status["review"] = {"attached": False, "kind": "sqlite", "optional": True, "source": str(bb_path)}

    # 4. Engine-level filesystem & config sandbox (allow ONLY Lakehouse Parquet layers + attached DB files)
    if lock_sandbox:
        parquet_dirs = [str(LAKEHOUSE_DIR / layer) for layer in ("bronze", "silver", "gold")]
        dirs_sql = ", ".join(_sql_quote(d) for d in parquet_dirs)
        con.execute(f"SET allowed_directories = [{dirs_sql}]")
        if allowed_paths:
            paths_sql = ", ".join(_sql_quote(p) for p in allowed_paths)
            con.execute(f"SET allowed_paths = [{paths_sql}]")
        con.execute("SET allow_community_extensions = false")
        con.execute("SET autoinstall_known_extensions = false")
        con.execute("SET autoload_known_extensions = false")
        con.execute("SET enable_external_access = false")
        con.execute("SET lock_configuration = true")

    return con, status


def _parse_limit(raw_limit: Any) -> int:
    if raw_limit is None:
        return DEFAULT_ROW_LIMIT
    if isinstance(raw_limit, bool) or not isinstance(raw_limit, (int, str)):
        raise TypeError(f"'limit' must be an integer between 1 and {MAX_ROW_LIMIT}.")
    try:
        parsed = int(raw_limit)
    except ValueError as exc:
        raise ValueError(f"'limit' must be an integer between 1 and {MAX_ROW_LIMIT}.") from exc
    return max(1, min(parsed, MAX_ROW_LIMIT))


_QUERY_FORMATS = {"json", "arrays", "tsv"}


def _parse_format(raw_fmt: Any) -> str:
    if raw_fmt is None:
        return "json"
    if not isinstance(raw_fmt, str):
        raise ValueError("'format' must be one of: json, arrays, tsv.")
    fmt_norm = raw_fmt.strip().lower() or "json"
    if fmt_norm not in _QUERY_FORMATS:
        raise ValueError(f"Unsupported query format {raw_fmt!r}; expected one of: json, arrays, tsv.")
    return fmt_norm


def _format_tsv_cell(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, (dict, list)):
        text = json.dumps(val, ensure_ascii=False, separators=(",", ":"))
    else:
        text = str(val)
    return text.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


def execute_federated_sql(sql: str, limit: Any = DEFAULT_ROW_LIMIT, fmt: Any = "json") -> dict[str, Any]:
    safe_limit = _parse_limit(limit)
    fmt_norm = _parse_format(fmt)
    t0 = time.perf_counter()
    con, _ = open_federated_connection(
        lock_sandbox=True,
        memory_limit=DUCKDB_MEMORY_LIMIT,
        threads=DUCKDB_THREADS,
    )
    try:
        validated = validate_readonly_sql(sql, con=con)
        timed_out = threading.Event()

        def _interrupt_query() -> None:
            timed_out.set()
            with contextlib.suppress(duckdb.Error):
                con.interrupt()

        timer = threading.Timer(QUERY_TIMEOUT_SECONDS, _interrupt_query)
        timer.daemon = True
        timer.start()
        try:
            cur = con.execute(validated)
            desc = cur.description or []
            columns = [col[0] for col in desc]
            raw_rows = cur.fetchmany(safe_limit + 1)
        except duckdb.Error as exc:
            if timed_out.is_set():
                raise TimeoutError(f"SQL query exceeded {QUERY_TIMEOUT_SECONDS:.1f}s timeout.") from exc
            raise
        finally:
            timer.cancel()
        truncated = len(raw_rows) > safe_limit
        if truncated:
            raw_rows = raw_rows[:safe_limit]
        safe_rows = [[_json_safe(val) for val in row] for row in raw_rows]
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        base = {
            "columns": columns,
            "row_count": len(safe_rows),
            "truncated": truncated,
            "limit": safe_limit,
            "duration_ms": duration_ms,
        }
        if fmt_norm == "arrays":
            return {**base, "format": "arrays", "rows": safe_rows}
        if fmt_norm == "tsv":
            header = "\t".join(_format_tsv_cell(col) for col in columns)
            lines = [header, *("\t".join(_format_tsv_cell(cell) for cell in row) for row in safe_rows)]
            return {**base, "format": "tsv", "tsv": "\n".join(lines)}
        return {
            **base,
            "rows": [
                {columns[idx]: cell for idx, cell in enumerate(row)}
                for row in safe_rows
            ],
        }
    finally:
        con.close()


def inspect_live_catalogs(*, use_cache: bool = True) -> dict[str, Any]:
    """Return live attached catalog introspection, cached for 15s by default."""
    def _compute() -> dict[str, Any]:
        con, status = open_federated_connection()
        try:
            databases: dict[str, dict[str, list[dict[str, Any]]]] = {}
            rows = con.execute(
                """
                SELECT table_catalog, table_schema, table_name, table_type
                FROM information_schema.tables
                WHERE table_catalog IN ('lh', 'pg', 'review')
                  AND table_schema NOT IN ('information_schema', 'pg_catalog')
                ORDER BY table_catalog, table_schema, table_name
                """
            ).fetchall()
            for cat, schema, tbl, ttype in rows:
                databases.setdefault(cat, {}).setdefault(schema, []).append(
                    {"name": tbl, "type": ttype, "fqn": f"{cat}.{schema}.{tbl}"}
                )

            parquet_files: list[str] = []
            for layer in ("bronze", "silver", "gold"):
                ldir = LAKEHOUSE_DIR / layer
                if ldir.is_dir():
                    for p in sorted(ldir.glob("*.parquet")):
                        parquet_files.append(f"/lakehouse/{layer}/{p.name}")

            external_engines: dict[str, Any] = {}
            if LOKI_ENABLED:
                external_engines["loki"] = {"upstream": LOKI_URL, "query_language": "LogQL"}
            if PROMETHEUS_ENABLED:
                external_engines["prometheus"] = {
                    "upstream": PROMETHEUS_URL,
                    "backend": METRICS_BACKEND,
                    "query_language": "PromQL",
                }
            return {
                "status": status,
                "duckdb_version": duckdb.__version__,
                "databases": databases,
                "parquet_files": parquet_files,
                "external_engines": external_engines,
            }
        finally:
            con.close()

    return _CATALOGS_PROBE_CACHE.get_or_compute(_compute, use_cache=use_cache)


def _http_probe(url: str, timeout: float = 1.5) -> tuple[bool, int | None, float]:
    """Probe an internal HTTP endpoint without proxy or credential leakage."""
    t0 = time.perf_counter()
    req = urllib.request.Request(url, method="GET")
    try:
        with _NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            code = int(getattr(resp, "status", 200))
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            return (200 <= code < 400), code, elapsed_ms
    except urllib.error.HTTPError as exc:
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return False, int(exc.code), elapsed_ms
    except (urllib.error.URLError, OSError, ValueError):
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return False, None, elapsed_ms


class _TTLCache:
    """Thread-safe short-lived cache for health and service probes."""

    def __init__(self, ttl_seconds: float = PROBE_CACHE_TTL_SECONDS) -> None:
        self._ttl = ttl_seconds
        self._lock = threading.Lock()
        self._expires_at = 0.0
        self._value: dict[str, Any] | None = None

    def get_or_compute(self, compute_fn: Any, *, use_cache: bool = True) -> dict[str, Any]:
        now = time.monotonic()
        if use_cache:
            with self._lock:
                if self._value is not None and now < self._expires_at:
                    return self._value
        value = compute_fn()
        with self._lock:
            self._value = value
            self._expires_at = time.monotonic() + self._ttl
        return value


_SERVICES_PROBE_CACHE = _TTLCache()
_HEALTH_PROBE_CACHE = _TTLCache()
_CATALOGS_PROBE_CACHE = _TTLCache(ttl_seconds=CATALOGS_CACHE_TTL_SECONDS)
_DIGEST_PROBE_CACHE = _TTLCache(ttl_seconds=DIGEST_CACHE_TTL_SECONDS)


def get_health_status(*, use_cache: bool = True) -> dict[str, Any]:
    """Return cached gateway & catalog health metadata."""
    def _compute() -> dict[str, Any]:
        con, status = open_federated_connection()
        con.close()
        cat = _CATALOG_CACHE.get()
        return {
            "status": "ok",
            "service": "stochology-query-gateway",
            "read_only": True,
            "duckdb_version": duckdb.__version__,
            "catalogs": status,
            "catalog_loaded": bool(cat.get("datasets")),
            "dataset_count": len(cat.get("datasets") or []),
        }

    return _HEALTH_PROBE_CACHE.get_or_compute(_compute, use_cache=use_cache)


def _effective_latency_ms(svc: dict[str, Any]) -> float:
    lat = svc.get("latency_ms")
    if lat is not None:
        return float(lat)
    return 0.0 if svc.get("ok") else 1500.0


def _pick_binding_service(services: list[dict[str, Any]]) -> str | None:
    failed = [s for s in services if not s.get("ok")]
    if failed:
        return sorted(failed, key=lambda s: (-_effective_latency_ms(s), str(s.get("id", ""))))[0]["id"]
    if services:
        slowest = max(services, key=_effective_latency_ms)
        if _effective_latency_ms(slowest) >= 500.0:
            return slowest["id"]
    return None


def get_leontief_digest(*, use_cache: bool = True) -> dict[str, Any]:
    """Return Tier 0/1 pre-folded non-compensatory Leontief cluster & data digest."""
    def _compute() -> dict[str, Any]:
        svc_data = probe_stack_services(use_cache=use_cache)
        services = svc_data.get("services") or []
        online_count = int(svc_data.get("online_count") or 0)
        total_count = int(svc_data.get("total_count") or len(services))
        max_latency_ms = float(svc_data.get("max_latency_ms") or 0.0)
        dataset_count = int(svc_data.get("dataset_count") or 0)
        checked_at_utc = svc_data.get("checked_at_utc")
        binding_service = _pick_binding_service(services)

        con, fed_status = open_federated_connection()
        try:
            attached_catalogs = sum(
                1 for k in ("lh", "pg", "review") if (fed_status.get(k) or {}).get("attached")
            )
            total_catalogs = 3
            lh_attached = bool((fed_status.get("lh") or {}).get("attached"))
            pg_attached = bool((fed_status.get("pg") or {}).get("attached"))

            sig_min_zero_orders: int | None = None
            total_orders: int | None = None
            if lh_attached:
                with contextlib.suppress(Exception):
                    row = con.execute(
                        "SELECT COUNT(*) FILTER (WHERE sig_min = 0), COUNT(*) FROM lh.gold.leontief_orders"
                    ).fetchone()
                    if row and len(row) >= 2 and isinstance(row[0], int) and isinstance(row[1], int):
                        sig_min_zero_orders = int(row[0])
                        total_orders = int(row[1])

            embedded_chunks: int | None = None
            total_chunks: int | None = None
            if pg_attached:
                with contextlib.suppress(Exception):
                    row = con.execute(
                        "SELECT COALESCE(SUM(embedded_chunks), 0), COALESCE(SUM(total_chunks), 0) "
                        "FROM pg.gold.v_vector_readiness"
                    ).fetchone()
                    if row and len(row) >= 2 and isinstance(row[0], (int, float)) and isinstance(row[1], (int, float)):
                        embedded_chunks = int(row[0])
                        total_chunks = int(row[1])
        finally:
            with contextlib.suppress(Exception):
                con.close()

        critical_down = any(
            not s.get("ok") and s.get("id") in ("postgres", "query-gateway") for s in services
        )
        if total_count > 0 and (online_count == 0 or critical_down or online_count <= total_count // 2):
            regime = "REGIME_III_B"
        elif not checked_at_utc or (online_count == total_count and not lh_attached) or attached_catalogs == 0:
            regime = "REGIME_III_A"
            if binding_service is None and not lh_attached:
                binding_service = "lakehouse-catalog"
        elif online_count < total_count or max_latency_ms >= 500.0 or (POSTGRES_ENABLED and not pg_attached):
            regime = "DEGRADED"
            if binding_service is None and POSTGRES_ENABLED and not pg_attached:
                binding_service = "postgres"
        else:
            regime = "NOMINAL"

        return {
            "regime": regime,
            "online_count": online_count,
            "total_count": total_count,
            "binding_service": binding_service,
            "max_latency_ms": max_latency_ms,
            "attached_catalogs": attached_catalogs,
            "total_catalogs": total_catalogs,
            "sig_min_zero_orders": sig_min_zero_orders,
            "total_orders": total_orders,
            "embedded_chunks": embedded_chunks,
            "total_chunks": total_chunks,
            "dataset_count": dataset_count,
            "checked_at_utc": checked_at_utc,
        }

    return _DIGEST_PROBE_CACHE.get_or_compute(_compute, use_cache=use_cache)


def probe_stack_services(*, use_cache: bool = True) -> dict[str, Any]:
    """Probe enabled Stochology k3s stack services and return Hub metadata."""
    return _SERVICES_PROBE_CACHE.get_or_compute(_probe_stack_services_uncached, use_cache=use_cache)


def _svc(
    svc_id: str,
    name: str,
    category: str,
    accent: str,
    port: str,
    description: str,
    url: str,
    ingress_url: str | None,
    probe: tuple[bool, int | None, float],
    primary_ui: bool,
    links: list[tuple[str, str]],
) -> dict[str, Any]:
    ok, code, ms = probe
    return {
        "id": svc_id,
        "name": name,
        "category": category,
        "accent": accent,
        "port": port,
        "description": description,
        "url": url,
        "ingress_url": ingress_url,
        "ok": ok,
        "http_status": code,
        "latency_ms": ms,
        "primary_ui": primary_ui,
        "links": [{"label": lbl, "url": u} for lbl, u in links],
    }


def _probe_stack_services_uncached() -> dict[str, Any]:
    """Uncached probe of enabled Stochology k3s stack services."""
    t_pg = time.perf_counter()
    con, fed_status = open_federated_connection()
    con.close()
    pg_ms = round((time.perf_counter() - t_pg) * 1000.0, 1)
    pg_ok = bool((fed_status.get("pg") or {}).get("attached"))
    cat = _CATALOG_CACHE.get()
    dataset_count = len(cat.get("datasets") or [])

    is_vm = METRICS_BACKEND == "victoriametrics"
    prom_probe_path = "/health" if is_vm else "/-/ready"

    specs: list[tuple[Any, ...]] = [
        (
            GRAFANA_ENABLED,
            "grafana",
            f"{GRAFANA_URL}/api/health",
            "Grafana Multi-DB",
            "Dashboards & Observability",
            "vital",
            ":3000",
            "3 provisioned dashboards (Lakehouse, OpenClaw Logs & Ops, k3s & Host Optimization).",
            "http://127.0.0.1:3000",
            "http://grafana.stochology.local",
            True,
            [
                ("Home", "http://127.0.0.1:3000/"),
                ("Lakehouse", "http://127.0.0.1:3000/d/stochology-lakehouse"),
                ("OpenClaw Ops", "http://127.0.0.1:3000/d/stochology-openclaw-ops"),
                ("k3s Optimization", "http://127.0.0.1:3000/d/k3s-host-optimization"),
            ],
        ),
        (
            OPENCLAW_ENABLED,
            "openclaw",
            f"{OPENCLAW_URL}/healthz",
            "OpenClaw Control UI",
            "AI & Data Catalog",
            "epi",
            ":18789",
            "OpenClaw 2026.12.8 Gateway (7 Stochology agents, .agents/skills, Portals, paired host execution node).",
            "http://127.0.0.1:18789",
            "http://openclaw.stochology.local",
            True,
            [
                ("Control UI", "http://127.0.0.1:18789/"),
                ("Healthz", "http://127.0.0.1:18789/healthz"),
            ],
        ),
        (
            True,
            "query-gateway",
            (True, 200, 0.0),
            "Data Catalog & Query Gateway",
            "AI & Data Catalog",
            "epi",
            ":8088",
            f"Human + Robot Data Catalog ({dataset_count} datasets) and read-only DuckDB SQL (Bronze/Silver/Gold/Graph/PostgreSQL).",
            "http://127.0.0.1:8088/catalog",
            "http://catalog.stochology.local/catalog",
            True,
            [("Data Catalog UI", "/catalog"), ("catalog.json", "/catalog.json"), ("OpenAPI 3.1", "/openapi.json")],
        ),
        (
            PROMETHEUS_ENABLED,
            "prometheus",
            f"{PROMETHEUS_URL}{prom_probe_path}",
            "VictoriaMetrics (Host & k3s)" if is_vm else "Prometheus (Host & k3s)",
            "Databases & Telemetry",
            "gov",
            ":9090",
            (
                "15d PromQL-compatible TSDB (VictoriaMetrics) scraping node-exporter, kube-state-metrics, kubelet cAdvisor, Loki, and Alloy."
                if is_vm
                else "15d TSDB scraping node-exporter, kube-state-metrics, kubelet cAdvisor, Loki, Alloy, and self."
            ),
            "http://127.0.0.1:9090",
            "http://prometheus.stochology.local",
            True,
            [
                ("vmui" if is_vm else "Graph UI", "http://127.0.0.1:9090/vmui/" if is_vm else "http://127.0.0.1:9090/"),
                ("Targets", "http://127.0.0.1:9090/targets"),
            ],
        ),
        (
            LOKI_ENABLED,
            "loki",
            f"{LOKI_URL}/ready",
            "Grafana Loki",
            "Databases & Telemetry",
            "gov",
            ":3100",
            "Log aggregation backend receiving redacted OpenClaw JSONL logs from Alloy (query via Grafana Explore).",
            "http://127.0.0.1:3100/ready",
            "http://loki.stochology.local/ready",
            False,
            [("Ready", "http://127.0.0.1:3100/ready"), ("Grafana Explore", "http://127.0.0.1:3000/explore")],
        ),
        (
            POSTGRES_ENABLED,
            "postgres",
            (pg_ok, 200 if pg_ok else None, pg_ms),
            "PostgreSQL 17 + pgvector",
            "Databases & Telemetry",
            "gov",
            ":5432",
            f"postgresql://{POSTGRES_USER}@127.0.0.1:5432/{POSTGRES_DB} (silver.*, gold.*, meta.*, ops.*, review.*, lake.*, pgvector HNSW & FTS GIN).",
            f"postgresql://{POSTGRES_USER}@127.0.0.1:5432/{POSTGRES_DB}",
            None,
            False,
            [("Inspect via Catalog", "/catalog?source=postgres")],
        ),
    ]

    active = [s for s in specs if s[0]]
    probe_targets = {s[1]: s[2] for s in active if isinstance(s[2], str)}
    probe_results: dict[str, tuple[bool, int | None, float]] = {}
    if probe_targets:
        with ThreadPoolExecutor(max_workers=max(1, len(probe_targets))) as pool:
            futures = {key: pool.submit(_http_probe, target_url) for key, target_url in probe_targets.items()}
            probe_results = {key: fut.result() for key, fut in futures.items()}

    services = [
        _svc(
            s[1], s[3], s[4], s[5], s[6], s[7], s[8], s[9],
            probe_results[s[1]] if isinstance(s[2], str) else s[2],
            s[10], s[11],
        )
        for s in active
    ]

    online_count = sum(1 for svc in services if svc["ok"])
    max_latency_ms = max((_effective_latency_ms(svc) for svc in services), default=0.0)
    return {
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "online_count": online_count,
        "total_count": len(services),
        "binding_service": _pick_binding_service(services),
        "dataset_count": dataset_count,
        "git_head": cat.get("git_head"),
        "max_latency_ms": max_latency_ms,
        "services": services,
    }


class _CatalogCache:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()
        self._mtime: float = -1.0
        self._data: dict[str, Any] | None = None

    def get(self) -> dict[str, Any]:
        with self._lock:
            if not self._path.is_file():
                return {
                    "catalog_version": "1.0",
                    "authority_rule": "book-src/ governs all derived artifacts.",
                    "generated_at_utc": None,
                    "warning": f"{self._path} not yet generated; run deploy.sh seed.",
                    "summary": {"total_datasets": 0, "sources": {}},
                    "sources": [],
                    "datasets": [],
                }
            mtime = self._path.stat().st_mtime
            if self._data is None or mtime != self._mtime:
                self._data = json.loads(self._path.read_text(encoding="utf-8"))
                self._mtime = mtime
            return self._data


_CATALOG_CACHE = _CatalogCache(LAKEHOUSE_DIR / "data-catalog.json")


def search_catalog(
    catalog: dict[str, Any],
    q: str = "",
    source: str = "",
    layer: str = "",
    tag: str = "",
) -> dict[str, Any]:
    datasets = catalog.get("datasets") or []
    q_norm = q.strip().lower()
    src_norm = source.strip().lower()
    layer_norm = layer.strip().lower()
    tag_norm = tag.strip().lower()

    results: list[dict[str, Any]] = []
    for ds in datasets:
        if src_norm and str(ds.get("source", "")).lower() != src_norm:
            continue
        if layer_norm and str(ds.get("layer", "")).lower() != layer_norm:
            continue
        if tag_norm:
            ds_tags = [str(t).lower() for t in (ds.get("tags") or [])]
            if tag_norm not in ds_tags:
                continue
        if q_norm:
            haystack_parts = [
                str(ds.get("id", "")),
                str(ds.get("name", "")),
                str(ds.get("fqn", "")),
                str(ds.get("source", "")),
                str(ds.get("layer", "")),
                str(ds.get("kind", "")),
                str(ds.get("description", "")),
                " ".join(str(t) for t in (ds.get("tags") or [])),
                " ".join(str(c.get("name", "")) for c in (ds.get("columns") or []) if isinstance(c, dict)),
                " ".join(str(s.get("query", "")) for s in (ds.get("sample_queries") or []) if isinstance(s, dict)),
                " ".join(str(x) for x in (ds.get("lineage", {}).get("upstream") or [])),
                " ".join(str(x) for x in (ds.get("lineage", {}).get("downstream") or [])),
            ]
            if q_norm not in " ".join(haystack_parts).lower():
                continue
        results.append(ds)

    return {
        "query": {"q": q, "source": source, "layer": layer, "tag": tag},
        "total_matches": len(results),
        "datasets": results,
    }


def build_openapi_spec() -> dict[str, Any]:
    def _get_op(
        op_id: str,
        summary: str,
        desc: str,
        *,
        code: str = "200",
        params: list[dict[str, Any]] | None = None,
        extra_responses: dict[str, dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        responses: dict[str, dict[str, str]] = {code: {"description": desc}}
        if extra_responses:
            responses.update(extra_responses)
        op: dict[str, Any] = {"operationId": op_id, "summary": summary}
        if params is not None:
            op["parameters"] = params
        op["responses"] = responses
        return {"get": op}

    def _post_op(
        op_id: str,
        summary: str,
        required: list[str],
        properties: dict[str, Any],
        ok_desc: str,
        err_desc: str,
    ) -> dict[str, Any]:
        return {
            "post": {
                "operationId": op_id,
                "summary": summary,
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": required,
                                "properties": properties,
                            }
                        }
                    },
                },
                "responses": {"200": {"description": ok_desc}, "400": {"description": err_desc}},
            }
        }

    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Stochology Federated Query Gateway & Data Catalog API",
            "version": "1.0.0",
            "description": (
                "Read-only federated SQL (DuckDB across Lakehouse Parquet/DuckDB + graph.* views, "
                "PostgreSQL+pgvector, and Review Blackboard SQLite) and complete Data Catalog "
                "for humans and autonomous agents. Authority rule: book-src/ governs all derived artifacts."
            ),
        },
        "servers": [
            {"url": "http://127.0.0.1:8088", "description": "Local loopback port"},
            {"url": "http://catalog.stochology.local", "description": "k3s Traefik Ingress"},
            {"url": "http://stochology-query-gateway:8088", "description": "In-cluster ClusterIP Service"},
        ],
        "paths": {
            "/": _get_op(
                "getServicesHub",
                "Unified Stochology Services Hub HTML portal linking all dashboards, OpenClaw, Data Catalog, databases, and observability UIs",
                "Offline-capable HTML5 Services Hub",
            ),
            "/hub": _get_op(
                "redirectServicesHub",
                "Backward-compatible redirect to the root Services Hub (/)",
                "Redirect to /",
                code="302",
            ),
            "/services": _get_op(
                "getServiceStatus",
                "Live health probe and endpoint directory for the enabled services in the Stochology k3s stack",
                "Service health status JSON",
            ),
            "/health": _get_op(
                "getHealth",
                "Gateway health and attached federated catalog status",
                "Health payload with catalog attachment state",
            ),
            "/digest": _get_op(
                "getLeontiefDigest",
                "Tier 0/1 pre-folded non-compensatory Leontief regime, binding service, and data readiness digest",
                "Leontief cluster & readiness digest JSON",
            ),
            "/catalogs": _get_op(
                "listLiveCatalogs",
                "Live introspection of attached DuckDB catalogs (lh, pg, review), Parquet files, and external engines",
                "Attached databases, schemas, and tables",
            ),
            "/catalog": _get_op(
                "getDataCatalog",
                "Interactive HTML Data Catalog & Federated Query Playground (Accept: text/html) or machine-readable Data Catalog JSON (Accept: application/json or ?format=json)",
                "Offline-capable HTML5 Data Catalog UI or complete catalog JSON document",
            ),
            "/catalog.json": _get_op(
                "getDataCatalogJson",
                "Complete machine-readable Data Catalog JSON across Bronze, Silver, Gold, Graph views, PostgreSQL ops.*/review.*/lake.*, Review Blackboard, Loki, and VictoriaMetrics/Prometheus",
                "Complete catalog JSON document",
            ),
            "/catalog/search": _get_op(
                "searchDataCatalog",
                "Search datasets by free-text query, source, layer, or semantic tag",
                "Filtered list of matching datasets",
                params=[
                    {"name": "q", "in": "query", "schema": {"type": "string"}, "description": "Keyword search across IDs, columns, tags, lineage, descriptions"},
                    {"name": "source", "in": "query", "schema": {"type": "string"}, "description": "Filter by source (lakehouse, postgres, review_blackboard, loki, prometheus)"},
                    {"name": "layer", "in": "query", "schema": {"type": "string"}, "description": "Filter by layer (bronze, silver, gold, meta, ops, graph, review, lake, blackboard, logs, metrics)"},
                    {"name": "tag", "in": "query", "schema": {"type": "string"}, "description": "Filter by semantic tag (e.g., leontief-non-compensatory, pgvector-hnsw)"},
                ],
            ),
            "/catalog/{dataset_id}": _get_op(
                "getDatasetById",
                "Retrieve full metadata, schema, lineage, checksums, and sample queries for a single dataset",
                "Dataset metadata object",
                params=[{"name": "dataset_id", "in": "path", "required": True, "schema": {"type": "string"}}],
                extra_responses={"404": {"description": "Dataset ID not found"}},
            ),
            "/query": _post_op(
                "executeFederatedSQL",
                "Execute a strictly read-only federated DuckDB SQL query across lh.*, pg.*, review.*, and /lakehouse/*.parquet",
                ["sql"],
                {
                    "sql": {"type": "string", "description": "Read-only SQL statement (SELECT/WITH/SHOW/DESCRIBE/EXPLAIN)"},
                    "limit": {"type": "integer", "default": 500, "minimum": 1, "maximum": 5000},
                    "format": {
                        "type": "string",
                        "enum": ["json", "arrays", "tsv"],
                        "default": "json",
                        "description": "Output shape: json (row objects, default), arrays (compact row lists), or tsv (tab-separated header + escaped rows).",
                    },
                },
                "Tabular query result with columns, rows, row_count, and duration_ms",
                "Rejected write/DDL SQL or syntax error",
            ),
            "/openapi.json": _get_op(
                "getOpenApiSpec",
                "OpenAPI 3.1.0 machine-discovery document",
                "OpenAPI 3.1.0 specification JSON",
            ),
        },
    }


_STATIC_DIR = Path(__file__).resolve().parent
_STATIC_ASSETS: dict[str, tuple[str, str]] = {
    "/assets/tokens.css": ("tokens.css", "text/css; charset=utf-8"),
    "/assets/ui.css": ("ui.css", "text/css; charset=utf-8"),
    "/assets/i18n.js": ("i18n.js", "application/javascript; charset=utf-8"),
    "/assets/ui.js": ("ui.js", "application/javascript; charset=utf-8"),
    "/assets/favicon.svg": ("favicon.svg", "image/svg+xml; charset=utf-8"),
}
_GET_JSON_ROUTES: dict[str, Any] = {
    "/services": probe_stack_services,
    "/health": get_health_status,
    "/digest": get_leontief_digest,
    "/catalogs": inspect_live_catalogs,
    "/catalog.json": _CATALOG_CACHE.get,
    "/openapi.json": build_openapi_spec,
}
_STATIC_CACHE_LOCK = threading.Lock()
_STATIC_CACHE: dict[str, tuple[float, bytes]] = {}


def _load_static_asset(filename: str) -> bytes:
    path = _STATIC_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"Missing static gateway asset: {path}")
    mtime = path.stat().st_mtime
    with _STATIC_CACHE_LOCK:
        cached = _STATIC_CACHE.get(filename)
        if cached is not None and cached[0] == mtime:
            return cached[1]
        content = path.read_bytes()
        _STATIC_CACHE[filename] = (mtime, content)
        return content


class QueryGatewayHandler(BaseHTTPRequestHandler):
    server_version = "StochologyQueryGateway/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        print(f"{ts} {self.address_string()} {format % args}", flush=True)

    def _send_cors(self) -> None:
        origin = (self.headers.get("Origin") or "").strip()
        allowed_origin = resolve_allowed_cors_origin(origin) if origin else None
        if allowed_origin is not None:
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept")

    def _send_text(
        self,
        status: int,
        content: str | bytes,
        content_type: str = "text/html; charset=utf-8",
        vary_accept: bool = False,
        send_body: bool = True,
    ) -> None:
        body = content if isinstance(content, bytes) else content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if vary_accept:
            self.send_header("Vary", "Accept")
        self._send_cors()
        self.end_headers()
        if send_body:
            self.wfile.write(body)

    def _send_json(
        self,
        status: int,
        payload: Any,
        vary_accept: bool = False,
        send_body: bool = True,
    ) -> None:
        self._send_text(
            status,
            json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            content_type="application/json; charset=utf-8",
            vary_accept=vary_accept,
            send_body=send_body,
        )

    def _send_error(self, status: int, exc: Any, send_body: bool = True) -> None:
        self._send_json(status, {"error": _sanitize_error(str(exc))}, send_body=send_body)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0 or length > MAX_BODY_BYTES:
            raise ValueError(f"Request body must be between 1 and {MAX_BODY_BYTES} bytes.")
        raw = self.rfile.read(length)
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise TypeError("JSON request body must be an object.")
        return data

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors()
        self.end_headers()

    def _handle_get_or_head(self, *, head_only: bool = False) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = urllib.parse.parse_qs(parsed.query)
        send_body = not head_only

        with _HANDLER_SEMAPHORE:
            try:
                if path == "/":
                    self._send_text(HTTPStatus.OK, _load_static_asset("hub.html"), send_body=send_body)
                    return

                if path in _STATIC_ASSETS:
                    filename, ctype = _STATIC_ASSETS[path]
                    self._send_text(HTTPStatus.OK, _load_static_asset(filename), content_type=ctype, send_body=send_body)
                    return

                if path == "/hub":
                    self.send_response(HTTPStatus.FOUND)
                    self._send_cors()
                    self.send_header("Location", "/")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return

                json_handler = _GET_JSON_ROUTES.get(path)
                if json_handler is not None:
                    self._send_json(HTTPStatus.OK, json_handler(), send_body=send_body)
                    return

                if path == "/catalog":
                    fmt = (qs.get("format") or [""])[0].strip().lower()
                    accept = (self.headers.get("Accept") or "").lower()
                    wants_json = fmt == "json" or ("application/json" in accept and "text/html" not in accept)
                    if wants_json:
                        self._send_json(HTTPStatus.OK, _CATALOG_CACHE.get(), vary_accept=True, send_body=send_body)
                    else:
                        self._send_text(HTTPStatus.OK, _load_static_asset("catalog.html"), vary_accept=True, send_body=send_body)
                    return

                if path == "/catalog/search":
                    cat = _CATALOG_CACHE.get()
                    res = search_catalog(
                        cat,
                        q=(qs.get("q") or [""])[0],
                        source=(qs.get("source") or [""])[0],
                        layer=(qs.get("layer") or [""])[0],
                        tag=(qs.get("tag") or [""])[0],
                    )
                    self._send_json(HTTPStatus.OK, res, send_body=send_body)
                    return

                if path.startswith("/catalog/"):
                    dataset_id = urllib.parse.unquote(path[len("/catalog/") :])
                    cat = _CATALOG_CACHE.get()
                    for ds in cat.get("datasets") or []:
                        if ds.get("id") == dataset_id or ds.get("fqn") == dataset_id:
                            self._send_json(HTTPStatus.OK, ds, send_body=send_body)
                            return
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Dataset '{dataset_id}' not found."}, send_body=send_body)
                    return

                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown path: {path}"}, send_body=send_body)
            except Exception as exc:  # noqa: BLE001
                self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, exc, send_body=send_body)

    def do_HEAD(self) -> None:
        self._handle_get_or_head(head_only=True)

    def do_GET(self) -> None:
        self._handle_get_or_head(head_only=False)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path.rstrip("/")

        with _HANDLER_SEMAPHORE:
            try:
                body = self._read_json_body()
            except (ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError, OSError) as exc:
                self._send_error(HTTPStatus.BAD_REQUEST, exc)
                return

            if path == "/query":
                try:
                    result = execute_federated_sql(
                        body.get("sql", ""),
                        limit=body.get("limit", DEFAULT_ROW_LIMIT),
                        fmt=body.get("format", "json"),
                    )
                    self._send_json(HTTPStatus.OK, result)
                except TimeoutError as exc:
                    self._send_error(HTTPStatus.GATEWAY_TIMEOUT, exc)
                except (ValueError, TypeError, duckdb.Error) as exc:
                    self._send_error(HTTPStatus.BAD_REQUEST, exc)
                except Exception as exc:  # noqa: BLE001
                    self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, exc)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown POST path: {path}"})


def main() -> int:
    server = ThreadingHTTPServer((GATEWAY_HOST, GATEWAY_PORT), QueryGatewayHandler)
    print(
        f"Stochology Federated Query Gateway listening on http://{GATEWAY_HOST}:{GATEWAY_PORT} "
        f"(DuckDB {duckdb.__version__}, read-only)",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
