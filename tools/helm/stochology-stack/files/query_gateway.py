#!/usr/bin/env python3
"""Stochology Federated Multi-Source Lakehouse Query Gateway & Data Catalog Server.

Exposes strictly read-only federated SQL (DuckDB over Lakehouse Parquet/DuckDB,
live PostgreSQL, and Review Blackboard SQLite), strictly read-only Neo4j Cypher,
a machine-readable Data Catalog + OpenAPI 3.1 spec, and an offline-capable
Interactive HTML Data Catalog & Query Playground.
"""

from __future__ import annotations

import base64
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

GATEWAY_HOST = os.environ.get("GATEWAY_HOST", "0.0.0.0")
GATEWAY_PORT = int(os.environ.get("GATEWAY_PORT", "8088"))
LAKEHOUSE_DIR = Path(os.environ.get("LAKEHOUSE_DIR", "/lakehouse"))
REVIEW_BLACKBOARD_DIR = Path(os.environ.get("REVIEW_BLACKBOARD_DIR", "/review-blackboard"))
DUCKDB_EXTENSION_DIR = os.environ.get("DUCKDB_EXTENSION_DIR", "")
POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "stochology-postgres")
POSTGRES_PORT = os.environ.get("POSTGRES_PORT", "5432")
POSTGRES_DB = os.environ.get("POSTGRES_DB", "stochology")
POSTGRES_USER = os.environ.get("POSTGRES_USER", "stochology")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "")
NEO4J_URL = os.environ.get("NEO4J_URL", "http://stochology-neo4j:7474/db/neo4j/query/v2")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "")
LOKI_URL = os.environ.get("LOKI_URL", "http://stochology-loki:3100")
PROMETHEUS_URL = os.environ.get("PROMETHEUS_URL", "http://stochology-prometheus:9090")
GRAFANA_URL = os.environ.get("GRAFANA_URL", "http://stochology-grafana:3000")
NEODASH_URL = os.environ.get("NEODASH_URL", "http://stochology-neodash:5005")
OPENCLAW_URL = os.environ.get("OPENCLAW_URL", "http://stochology-openclaw:18789")

MAX_BODY_BYTES = 262_144
DEFAULT_ROW_LIMIT = 500
MAX_ROW_LIMIT = 5000
DUCKDB_MEMORY_LIMIT = os.environ.get("DUCKDB_MEMORY_LIMIT", "512MB")
DUCKDB_THREADS = max(1, int(os.environ.get("DUCKDB_THREADS", "2")))
QUERY_TIMEOUT_SECONDS = float(os.environ.get("QUERY_TIMEOUT_SECONDS", "10.0"))
GATEWAY_MAX_CONCURRENT = max(1, int(os.environ.get("GATEWAY_MAX_CONCURRENT", "16")))
PROBE_CACHE_TTL_SECONDS = float(os.environ.get("PROBE_CACHE_TTL_SECONDS", "5.0"))
DEFAULT_CORS_ORIGINS = "http://127.0.0.1:*,http://localhost:*,http://catalog.stochology.local"

_HANDLER_SEMAPHORE = threading.BoundedSemaphore(GATEWAY_MAX_CONCURRENT)


def _match_cors_pattern(origin: str, pattern: str) -> bool:
    orig = origin.strip().rstrip("/")
    pat = pattern.strip().rstrip("/")
    if not orig or not pat:
        return False
    if pat.endswith(":*"):
        prefix = pat[:-2]
        if orig == prefix:
            return True
        if orig.startswith(prefix + ":"):
            port_part = orig[len(prefix) + 1 :]
            return port_part.isdigit() and 1 <= int(port_part) <= 65535
        return False
    return orig == pat


def is_allowed_cors_origin(origin: str) -> bool:
    """Return True when Origin matches the configured local/loopback CORS allowlist."""
    raw_allowlist = os.environ.get("QUERY_GATEWAY_CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
    return any(_match_cors_pattern(origin, pat) for pat in raw_allowlist.split(",") if pat.strip())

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

_CYPHER_FORBIDDEN_RE = re.compile(
    r"\b("
    r"CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|LOAD|FOREACH|"
    r"ALTER|GRANT|DENY|REVOKE|TERMINATE|STOP|START"
    r")\b",
    re.IGNORECASE,
)

_CYPHER_FORBIDDEN_SHOW_RE = re.compile(
    r"\bSHOW\s+(?:ALL\s+|DEFAULT\s+|HOME\s+)?("
    r"USERS?|ROLES?|PRIVILEGES?|DATABASES?|SETTINGS?|TRANSACTIONS?|SERVERS?|ALIASES?|CURRENT\s+USER"
    r")\b",
    re.IGNORECASE,
)

_CYPHER_FORBIDDEN_CALL_RE = re.compile(
    r"\bCALL\s+(?:dbms\s*\.|db\s*\.\s*(?:create|drop|await|clearQueryCaches|resample|prepareForReplanning)|"
    r"apoc\s*\.|tx\s*\.|cdc\s*\.|gds\s*\.\s*\S*\s*\.\s*write)",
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


def _strip_cypher_comments_and_strings(text: str) -> str:
    """Strip Cypher comments and quoted string literals while unquoting backtick identifiers."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if text[i : i + 2] == "//":
            while i < n and text[i] != "\n":
                i += 1
            out.append(" ")
        elif text[i : i + 2] == "/*":
            i += 2
            while i < n - 1 and text[i : i + 2] != "*/":
                i += 1
            i = min(n, i + 2)
            out.append(" ")
        elif ch in ("'", '"'):
            quote = ch
            i += 1
            while i < n:
                if text[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if text[i] == quote:
                    i += 1
                    break
                i += 1
            out.append(" ")
        elif ch == "`":
            # Backticks in Cypher quote identifiers (e.g. `dbms`.`components`): preserve text!
            i += 1
            ident: list[str] = []
            while i < n:
                if text[i] == "`":
                    if i + 1 < n and text[i + 1] == "`":
                        ident.append("`")
                        i += 2
                        continue
                    i += 1
                    break
                ident.append(text[i])
                i += 1
            out.append("".join(ident))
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


def validate_readonly_cypher(statement: str) -> str:
    if not isinstance(statement, str) or not statement.strip():
        raise ValueError("Cypher statement must be a non-empty string.")
    cleaned = _strip_cypher_comments_and_strings(statement).strip()
    if not cleaned:
        raise ValueError("Cypher statement contains no executable clause.")
    body = cleaned.rstrip(";").strip()
    if ";" in body:
        raise ValueError("Multiple Cypher statements are not permitted.")
    show_match = _CYPHER_FORBIDDEN_SHOW_RE.search(body)
    if show_match:
        raise ValueError(f"Forbidden admin Cypher SHOW command detected: '{show_match.group(0)}'.")
    call_match = _CYPHER_FORBIDDEN_CALL_RE.search(body)
    if call_match:
        raise ValueError(f"Forbidden Cypher procedure call detected: '{call_match.group(0)}'.")
    match = _CYPHER_FORBIDDEN_RE.search(body)
    if match:
        raise ValueError(f"Forbidden write/admin Cypher clause detected: '{match.group(1).upper()}'.")
    return statement.strip()


def _sanitize_error(msg: str) -> str:
    sanitized = str(msg)
    for secret in (POSTGRES_PASSWORD, NEO4J_PASSWORD):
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
        except Exception as exc:
            status["lh"] = {"attached": False, "kind": "duckdb", "error": _sanitize_error(str(exc))}
    else:
        status["lh"] = {"attached": False, "kind": "duckdb", "error": f"{lh_path} not found"}

    # 2. Live PostgreSQL via DuckDB postgres extension using a SECRET (password never enters duckdb_databases())
    if POSTGRES_HOST and POSTGRES_DB and POSTGRES_USER:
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
        except Exception as exc:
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
            except Exception:
                # On read-only mounts of WAL-mode SQLite files, immutable URI avoids -shm creation.
                con.execute(f"ATTACH {_sql_quote(f'file:{bb_path}?immutable=1')} AS review (TYPE SQLITE, READ_ONLY)")
            allowed_paths.append(str(bb_path))
            status["review"] = {"attached": True, "kind": "sqlite", "mode": "READ_ONLY", "source": str(bb_path)}
        except Exception as exc:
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
        raise ValueError(f"'limit' must be an integer between 1 and {MAX_ROW_LIMIT}.")
    try:
        parsed = int(raw_limit)
    except ValueError as exc:
        raise ValueError(f"'limit' must be an integer between 1 and {MAX_ROW_LIMIT}.") from exc
    return max(1, min(parsed, MAX_ROW_LIMIT))


def execute_federated_sql(sql: str, limit: Any = DEFAULT_ROW_LIMIT) -> dict[str, Any]:
    safe_limit = _parse_limit(limit)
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
            try:
                con.interrupt()
            except Exception:
                pass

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
        rows = [
            {columns[idx]: _json_safe(val) for idx, val in enumerate(row)}
            for row in raw_rows
        ]
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "truncated": truncated,
            "limit": safe_limit,
            "duration_ms": duration_ms,
        }
    finally:
        con.close()


def execute_readonly_cypher(statement: str, parameters: Any = None) -> dict[str, Any]:
    validated = validate_readonly_cypher(statement)
    if parameters is not None and not isinstance(parameters, dict):
        raise ValueError("'parameters' must be a JSON object when provided.")
    t0 = time.perf_counter()
    payload: dict[str, Any] = {"statement": validated, "accessMode": "READ"}
    if parameters:
        payload["parameters"] = parameters
    body = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if NEO4J_USER:
        token = base64.b64encode(f"{NEO4J_USER}:{NEO4J_PASSWORD}".encode("utf-8")).decode("ascii")
        headers["Authorization"] = f"Basic {token}"
    req = urllib.request.Request(NEO4J_URL, data=body, headers=headers, method="POST")
    try:
        with _NO_PROXY_OPENER.open(req, timeout=20) as resp:
            parsed = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Neo4j HTTP {exc.code}: {_sanitize_error(err_body[:400])}") from exc
    except Exception as exc:
        raise RuntimeError(f"Neo4j query failed: {_sanitize_error(str(exc))}") from exc

    errors = parsed.get("errors")
    if errors:
        msg = "; ".join(e.get("message", str(e)) for e in errors if isinstance(e, dict))
        raise ValueError(f"Neo4j Cypher error: {_sanitize_error(msg)}")

    data = parsed.get("data") or {}
    columns = list(data.get("fields") or [])
    values = list(data.get("values") or [])
    rows = [
        {columns[idx]: _json_safe(val) for idx, val in enumerate(row)}
        for row in values
    ]
    duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "duration_ms": duration_ms,
    }


def inspect_live_catalogs() -> dict[str, Any]:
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

        return {
            "status": status,
            "duckdb_version": duckdb.__version__,
            "databases": databases,
            "parquet_files": parquet_files,
            "external_engines": {
                "neo4j": {"endpoint": "/cypher", "read_only": True, "upstream": NEO4J_URL},
                "loki": {"upstream": LOKI_URL, "query_language": "LogQL"},
                "prometheus": {"upstream": PROMETHEUS_URL, "query_language": "PromQL"},
            },
        }
    finally:
        con.close()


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
    except Exception:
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


def probe_stack_services(*, use_cache: bool = True) -> dict[str, Any]:
    """Probe all 8 core Stochology k3s stack services and return Hub metadata."""
    return _SERVICES_PROBE_CACHE.get_or_compute(_probe_stack_services_uncached, use_cache=use_cache)


def _probe_stack_services_uncached() -> dict[str, Any]:
    """Uncached probe of all 8 core Stochology k3s stack services."""
    t_pg = time.perf_counter()
    con, fed_status = open_federated_connection()
    con.close()
    pg_ms = round((time.perf_counter() - t_pg) * 1000.0, 1)
    pg_ok = bool((fed_status.get("pg") or {}).get("attached"))
    cat = _CATALOG_CACHE.get()
    dataset_count = len(cat.get("datasets") or [])

    neo4j_base = NEO4J_URL.rsplit("/db/", 1)[0] if "/db/" in NEO4J_URL else NEO4J_URL.rstrip("/")
    probe_targets = {
        "openclaw": f"{OPENCLAW_URL}/healthz",
        "grafana": f"{GRAFANA_URL}/api/health",
        "neodash": f"{NEODASH_URL}/",
        "neo4j": f"{neo4j_base}/",
        "prometheus": f"{PROMETHEUS_URL}/-/ready",
        "loki": f"{LOKI_URL}/ready",
    }
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {key: pool.submit(_http_probe, target_url) for key, target_url in probe_targets.items()}
        probe_results = {key: fut.result() for key, fut in futures.items()}

    oc_ok, oc_code, oc_ms = probe_results["openclaw"]
    gf_ok, gf_code, gf_ms = probe_results["grafana"]
    nd_ok, nd_code, nd_ms = probe_results["neodash"]
    nj_ok, nj_code, nj_ms = probe_results["neo4j"]
    pr_ok, pr_code, pr_ms = probe_results["prometheus"]
    lk_ok, lk_code, lk_ms = probe_results["loki"]

    services = [
        {
            "id": "grafana",
            "name": "Grafana Multi-DB",
            "category": "Dashboards & Observability",
            "accent": "vital",
            "port": ":3000",
            "description": "3 provisioned dashboards (Lakehouse, OpenClaw Logs & Ops, k3s & Host Optimization) across 5 datasources.",
            "url": "http://127.0.0.1:3000",
            "ingress_url": "http://grafana.stochology.local",
            "ok": gf_ok,
            "http_status": gf_code,
            "latency_ms": gf_ms,
            "primary_ui": True,
            "links": [
                {"label": "Home", "url": "http://127.0.0.1:3000/"},
                {"label": "Lakehouse", "url": "http://127.0.0.1:3000/d/stochology-lakehouse"},
                {"label": "OpenClaw Ops", "url": "http://127.0.0.1:3000/d/stochology-openclaw-ops"},
                {"label": "k3s Optimization", "url": "http://127.0.0.1:3000/d/k3s-host-optimization"},
            ],
        },
        {
            "id": "neodash",
            "name": "NeoDash Dual Atlas",
            "category": "Dashboards & Observability",
            "accent": "vital",
            "port": ":5005",
            "description": "4-page interactive graph dashboard (28 cards) for 35 Orders, G1 DAG, J(7,3), Guard Sites T1-T7, and Lean 4 proofs.",
            "url": "http://127.0.0.1:5005",
            "ingress_url": "http://neodash.stochology.local",
            "ok": nd_ok,
            "http_status": nd_code,
            "latency_ms": nd_ms,
            "primary_ui": True,
            "links": [
                {"label": "Open NeoDash", "url": "http://127.0.0.1:5005/"},
            ],
        },
        {
            "id": "openclaw",
            "name": "OpenClaw Control UI",
            "category": "AI & Data Catalog",
            "accent": "epi",
            "port": ":18789",
            "description": "OpenClaw 2026.12.8 Gateway (10 imported agents, .agents/skills, Portals, paired host execution node).",
            "url": "http://127.0.0.1:18789",
            "ingress_url": "http://openclaw.stochology.local",
            "ok": oc_ok,
            "http_status": oc_code,
            "latency_ms": oc_ms,
            "primary_ui": True,
            "links": [
                {"label": "Control UI", "url": "http://127.0.0.1:18789/"},
                {"label": "Healthz", "url": "http://127.0.0.1:18789/healthz"},
            ],
        },
        {
            "id": "query-gateway",
            "name": "Data Catalog & Query Gateway",
            "category": "AI & Data Catalog",
            "accent": "epi",
            "port": ":8088",
            "description": f"Human + Robot Data Catalog ({dataset_count} datasets) and strictly read-only federated DuckDB SQL + Cypher playground.",
            "url": "http://127.0.0.1:8088",
            "ingress_url": "http://catalog.stochology.local",
            "ok": True,
            "http_status": 200,
            "latency_ms": 0.0,
            "primary_ui": True,
            "links": [
                {"label": "Data Catalog UI", "url": "/"},
                {"label": "catalog.json", "url": "/catalog"},
                {"label": "OpenAPI 3.1", "url": "/openapi.json"},
            ],
        },
        {
            "id": "neo4j",
            "name": "Neo4j 5 Browser",
            "category": "Databases & Telemetry",
            "accent": "gov",
            "port": ":7474",
            "description": "Neo4j 5 Community Property Graph (bolt://127.0.0.1:7687 and HTTP Query API v2 on :7474).",
            "url": "http://127.0.0.1:7474",
            "ingress_url": "http://neo4j.stochology.local",
            "ok": nj_ok,
            "http_status": nj_code,
            "latency_ms": nj_ms,
            "primary_ui": True,
            "links": [
                {"label": "Neo4j Browser", "url": "http://127.0.0.1:7474/browser/"},
            ],
        },
        {
            "id": "prometheus",
            "name": "Prometheus (Host & k3s)",
            "category": "Databases & Telemetry",
            "accent": "gov",
            "port": ":9090",
            "description": "15d TSDB scraping node-exporter, kube-state-metrics, kubelet cAdvisor, Loki, Alloy, and self.",
            "url": "http://127.0.0.1:9090",
            "ingress_url": "http://prometheus.stochology.local",
            "ok": pr_ok,
            "http_status": pr_code,
            "latency_ms": pr_ms,
            "primary_ui": True,
            "links": [
                {"label": "Graph UI", "url": "http://127.0.0.1:9090/"},
                {"label": "Targets", "url": "http://127.0.0.1:9090/targets"},
            ],
        },
        {
            "id": "loki",
            "name": "Grafana Loki",
            "category": "Databases & Telemetry",
            "accent": "gov",
            "port": ":3100",
            "description": "Log aggregation backend receiving redacted OpenClaw JSONL logs from Alloy (query via Grafana Explore).",
            "url": "http://127.0.0.1:3100/ready",
            "ingress_url": "http://loki.stochology.local/ready",
            "ok": lk_ok,
            "http_status": lk_code,
            "latency_ms": lk_ms,
            "primary_ui": False,
            "links": [
                {"label": "Ready", "url": "http://127.0.0.1:3100/ready"},
                {"label": "Grafana Explore", "url": "http://127.0.0.1:3000/explore"},
            ],
        },
        {
            "id": "postgres",
            "name": "PostgreSQL 17 + pgvector",
            "category": "Databases & Telemetry",
            "accent": "gov",
            "port": ":5432",
            "description": f"postgresql://{POSTGRES_USER}@127.0.0.1:5432/{POSTGRES_DB} (silver.*, gold.*, meta.*, ops.*, HNSW vector & FTS GIN).",
            "url": f"postgresql://{POSTGRES_USER}@127.0.0.1:5432/{POSTGRES_DB}",
            "ingress_url": None,
            "ok": pg_ok,
            "http_status": 200 if pg_ok else None,
            "latency_ms": pg_ms,
            "primary_ui": False,
            "links": [
                {"label": "Inspect via Catalog", "url": "/?source=postgres"},
            ],
        },
    ]

    online_count = sum(1 for svc in services if svc["ok"])
    max_latency_ms = max((svc["latency_ms"] for svc in services if svc["ok"] and svc["latency_ms"] is not None), default=0.0)
    return {
        "checked_at_utc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "online_count": online_count,
        "total_count": len(services),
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
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Stochology Federated Query Gateway & Data Catalog API",
            "version": "1.0.0",
            "description": (
                "Read-only federated SQL (DuckDB across Lakehouse Parquet/DuckDB, PostgreSQL+pgvector, "
                "and Review Blackboard SQLite), read-only Neo4j Cypher proxy, and complete Data Catalog "
                "for humans and autonomous agents. Authority rule: book-src/ governs all derived artifacts."
            ),
        },
        "servers": [
            {"url": "http://127.0.0.1:8088", "description": "Local loopback port"},
            {"url": "http://catalog.stochology.local", "description": "k3s Traefik Ingress"},
            {"url": "http://stochology-query-gateway:8088", "description": "In-cluster ClusterIP Service"},
        ],
        "paths": {
            "/": {
                "get": {
                    "operationId": "getCatalogUI",
                    "summary": "Interactive HTML Data Catalog & Federated Query Playground",
                    "responses": {"200": {"description": "Offline-capable HTML5 web interface"}},
                }
            },
            "/hub": {
                "get": {
                    "operationId": "getServicesHub",
                    "summary": "Unified Stochology Services Hub HTML portal linking all dashboards, OpenClaw, databases, and observability UIs",
                    "responses": {"200": {"description": "Offline-capable HTML5 Services Hub"}},
                }
            },
            "/services": {
                "get": {
                    "operationId": "getServiceStatus",
                    "summary": "Live health probe and endpoint directory for all 8 services in the Stochology k3s stack",
                    "responses": {"200": {"description": "Service health status JSON"}},
                }
            },
            "/health": {
                "get": {
                    "operationId": "getHealth",
                    "summary": "Gateway health and attached federated catalog status",
                    "responses": {"200": {"description": "Health payload with catalog attachment state"}},
                }
            },
            "/catalogs": {
                "get": {
                    "operationId": "listLiveCatalogs",
                    "summary": "Live introspection of attached DuckDB catalogs (lh, pg, review), Parquet files, and external engines",
                    "responses": {"200": {"description": "Attached databases, schemas, and tables"}},
                }
            },
            "/catalog": {
                "get": {
                    "operationId": "getDataCatalog",
                    "summary": "Complete machine-readable Data Catalog across Bronze, Silver, Gold, PostgreSQL ops.*, Neo4j, Review Blackboard, Loki, and Prometheus",
                    "responses": {"200": {"description": "Complete catalog JSON document"}},
                }
            },
            "/catalog/search": {
                "get": {
                    "operationId": "searchDataCatalog",
                    "summary": "Search datasets by free-text query, source, layer, or semantic tag",
                    "parameters": [
                        {"name": "q", "in": "query", "schema": {"type": "string"}, "description": "Keyword search across IDs, columns, tags, lineage, descriptions"},
                        {"name": "source", "in": "query", "schema": {"type": "string"}, "description": "Filter by source (lakehouse, postgres, neo4j, review_blackboard, loki, prometheus)"},
                        {"name": "layer", "in": "query", "schema": {"type": "string"}, "description": "Filter by layer (bronze, silver, gold, meta, ops, graph, blackboard, logs, metrics)"},
                        {"name": "tag", "in": "query", "schema": {"type": "string"}, "description": "Filter by semantic tag (e.g., leontief-non-compensatory, pgvector-hnsw)"},
                    ],
                    "responses": {"200": {"description": "Filtered list of matching datasets"}},
                }
            },
            "/catalog/{dataset_id}": {
                "get": {
                    "operationId": "getDatasetById",
                    "summary": "Retrieve full metadata, schema, lineage, checksums, and sample queries for a single dataset",
                    "parameters": [
                        {"name": "dataset_id", "in": "path", "required": True, "schema": {"type": "string"}}
                    ],
                    "responses": {
                        "200": {"description": "Dataset metadata object"},
                        "404": {"description": "Dataset ID not found"},
                    },
                }
            },
            "/query": {
                "post": {
                    "operationId": "executeFederatedSQL",
                    "summary": "Execute a strictly read-only federated DuckDB SQL query across lh.*, pg.*, review.*, and /lakehouse/*.parquet",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["sql"],
                                    "properties": {
                                        "sql": {"type": "string", "description": "Read-only SQL statement (SELECT/WITH/SHOW/DESCRIBE/EXPLAIN)"},
                                        "limit": {"type": "integer", "default": 500, "minimum": 1, "maximum": 5000},
                                    },
                                }
                            }
                        },
                    },
                    "responses": {
                        "200": {"description": "Tabular query result with columns, rows, row_count, and duration_ms"},
                        "400": {"description": "Rejected write/DDL SQL or syntax error"},
                    },
                }
            },
            "/cypher": {
                "post": {
                    "operationId": "executeReadonlyCypher",
                    "summary": "Execute a strictly read-only Cypher query against the Neo4j 5 Knowledge Graph",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["statement"],
                                    "properties": {
                                        "statement": {"type": "string", "description": "Read-only Cypher MATCH/RETURN/CALL db.* statement"},
                                        "parameters": {"type": "object", "additionalProperties": True},
                                    },
                                }
                            }
                        },
                    },
                    "responses": {
                        "200": {"description": "Normalized Cypher result with columns, rows, row_count, and duration_ms"},
                        "400": {"description": "Rejected write Cypher clause or syntax error"},
                    },
                }
            },
            "/openapi.json": {
                "get": {
                    "operationId": "getOpenApiSpec",
                    "summary": "OpenAPI 3.1.0 machine-discovery document",
                    "responses": {"200": {"description": "OpenAPI 3.1.0 specification JSON"}},
                }
            },
        },
    }


CATALOG_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Stochology Data Catalog &amp; Federated Query Gateway</title>
<style>
  :root {
    --bg: #0f1419; --surface: #171f29; --surface2: #1e2836; --border: #2c3a4d;
    --text: #e6edf3; --muted: #93a4b8; --accent: #4da3ff; --accent2: #3ddc97;
    --warn: #ffb84d; --danger: #ff6b6b; --code-bg: #0b1016;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
         background: var(--bg); color: var(--text); line-height: 1.5; }
  header { background: var(--surface); border-bottom: 1px solid var(--border); padding: 16px 24px;
           display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; }
  header h1 { margin: 0; font-size: 1.25rem; letter-spacing: 0.01em; }
  header .sub { color: var(--muted); font-size: 0.85rem; }
  .links { display: flex; gap: 10px; flex-wrap: wrap; }
  .links a { color: var(--accent); text-decoration: none; font-size: 0.85rem; padding: 5px 10px;
             border: 1px solid var(--border); border-radius: 6px; background: var(--surface2); }
  .links a:hover { border-color: var(--accent); }
  main { max-width: 1400px; margin: 0 auto; padding: 20px 24px 60px; display: grid;
         grid-template-columns: 1.2fr 1fr; gap: 20px; }
  @media (max-width: 1050px) { main { grid-template-columns: 1fr; } }
  .panel { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 16px; }
  .kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; margin-bottom: 16px; }
  .kpi { background: var(--surface2); border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; }
  .kpi .val { font-size: 1.35rem; font-weight: 700; color: var(--accent2); }
  .kpi .lbl { font-size: 0.75rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
  .controls { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }
  input[type="search"], select, textarea {
    background: var(--code-bg); color: var(--text); border: 1px solid var(--border);
    border-radius: 6px; padding: 8px 10px; font-size: 0.9rem;
  }
  input[type="search"] { flex: 1; min-width: 200px; }
  textarea { width: 100%; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.85rem;
             min-height: 120px; resize: vertical; }
  button { background: var(--accent); color: #08111a; border: none; border-radius: 6px; padding: 8px 14px;
           font-weight: 600; cursor: pointer; font-size: 0.85rem; }
  button.secondary { background: var(--surface2); color: var(--text); border: 1px solid var(--border); }
  button:hover { opacity: 0.92; }
  .tabs { display: flex; gap: 6px; margin-bottom: 10px; }
  .tab { padding: 6px 12px; border-radius: 6px; cursor: pointer; background: var(--surface2);
         border: 1px solid var(--border); color: var(--muted); font-size: 0.85rem; font-weight: 600; }
  .tab.active { background: var(--accent); color: #08111a; border-color: var(--accent); }
  .card { background: var(--surface2); border: 1px solid var(--border); border-radius: 8px;
          margin-bottom: 10px; overflow: hidden; }
  .card summary { padding: 12px 14px; cursor: pointer; list-style: none; display: flex;
                  flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; }
  .card summary::-webkit-details-marker { display: none; }
  .card-body { padding: 0 14px 14px; border-top: 1px solid var(--border); font-size: 0.86rem; }
  .fqn { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 600; color: var(--accent); }
  .badge { display: inline-block; padding: 2px 7px; border-radius: 99px; font-size: 0.72rem;
           font-weight: 600; background: #233245; color: #b7d3f2; margin-right: 4px; }
  .badge.layer { background: #1d352a; color: #7ce8b4; }
  .badge.tag { background: #2c253b; color: #cbb6ff; }
  .meta-line { color: var(--muted); font-size: 0.78rem; margin: 6px 0; }
  table { width: 100%; border-collapse: collapse; font-size: 0.8rem; margin-top: 8px; }
  th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--border); vertical-align: top; }
  th { color: var(--muted); font-weight: 600; background: var(--code-bg); position: sticky; top: 0; }
  .table-wrap { max-height: 360px; overflow: auto; border: 1px solid var(--border); border-radius: 6px; margin-top: 10px; }
  pre { background: var(--code-bg); border: 1px solid var(--border); border-radius: 6px; padding: 10px;
        overflow-x: auto; font-size: 0.78rem; margin: 6px 0; }
  .status-ok { color: var(--accent2); }
  .status-err { color: var(--danger); }
  .sample-box { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-top: 8px; }
  .authority { font-size: 0.78rem; color: var(--warn); margin-bottom: 12px; }
</style>
</head>
<body>
<header>
  <div>
    <h1>Stochology Data Catalog &amp; Federated Query Gateway</h1>
    <div class="sub">Read-only DuckDB (<code>lh.*</code>, <code>pg.*</code>, <code>review.*</code>, Parquet) + Neo4j Cypher + Loki &amp; Prometheus Catalog</div>
  </div>
  <div class="links">
    <a href="/hub">Services Hub</a>
    <a href="/catalog" target="_blank">catalog.json</a>
    <a href="/catalogs" target="_blank">/catalogs</a>
    <a href="/openapi.json" target="_blank">openapi.json</a>
    <a href="/health" target="_blank">/health</a>
  </div>
</header>

<main>
  <section class="panel">
    <div class="authority" id="authority">Authority Rule: book-src/ governs all derived artifacts.</div>
    <div class="kpis" id="kpis"></div>
    <div class="controls">
      <input type="search" id="searchInput" placeholder="Search datasets, columns, tags, lineage (e.g. leontief, pgvector, ops, neo4j)...">
      <select id="sourceFilter"><option value="">All Sources</option></select>
      <select id="layerFilter"><option value="">All Layers</option></select>
      <select id="tagFilter"><option value="">All Tags</option></select>
    </div>
    <div id="matchCount" class="meta-line">Loading catalog...</div>
    <div id="datasetList"></div>
  </section>

  <section class="panel">
    <h2 style="margin-top:0;font-size:1.05rem;">Federated Query Playground (Strictly Read-Only)</h2>
    <div class="tabs">
      <div class="tab active" id="tabSql" onclick="setMode('sql')">Federated SQL (DuckDB)</div>
      <div class="tab" id="tabCypher" onclick="setMode('cypher')">Knowledge Graph (Cypher)</div>
    </div>
    <textarea id="queryInput">SELECT o.id, o.ch, o.stratum, o.regime, o.sig_min, o.binding_axes,
       (SELECT COUNT(*) FROM pg.ops.agents) AS openclaw_agents
FROM lh.gold.leontief_orders o
ORDER BY o.sig_min ASC, o.id ASC
LIMIT 15</textarea>
    <div class="controls" style="margin-top:10px;align-items:center;">
      <button onclick="runQuery()">Run Query</button>
      <button class="secondary" onclick="loadExample('federated')">Cross-DB Join Example</button>
      <button class="secondary" onclick="loadExample('cypher')">Neo4j 35 Orders</button>
      <span id="queryStatus" class="meta-line" style="margin-left:auto;"></span>
    </div>
    <div id="resultBox"></div>
  </section>
</main>

<script>
let CATALOG = null;
let FILTERED_DATASETS = [];
let MODE = 'sql';

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

function setMode(m) {
  MODE = m;
  document.getElementById('tabSql').classList.toggle('active', m === 'sql');
  document.getElementById('tabCypher').classList.toggle('active', m === 'cypher');
}

function loadExample(kind) {
  if (kind === 'federated') {
    setMode('sql');
    document.getElementById('queryInput').value =
      "SELECT o.id, o.stratum, o.regime, o.sig_min, o.binding_axes,\n" +
      "       v.source_type, v.total_chunks, v.fts_ready_chunks, v.embedded_chunks\n" +
      "FROM lh.gold.leontief_orders o\n" +
      "CROSS JOIN pg.gold.v_vector_readiness v\n" +
      "WHERE v.source_type = 'chapter'\n" +
      "ORDER BY o.sig_min ASC, o.id ASC\nLIMIT 15";
  } else if (kind === 'cypher') {
    setMode('cypher');
    document.getElementById('queryInput').value =
      "MATCH (o:Order)-[:IN_STRATUM]->(s:Stratum)\n" +
      "RETURN o.id AS order_id, o.name AS name, s.id AS stratum, o.regime AS regime, o.sigMin AS sig_min\n" +
      "ORDER BY o.id LIMIT 35";
  }
}

function runSample(lang, query) {
  if (lang === 'cypher') setMode('cypher');
  else if (lang === 'sql') setMode('sql');
  document.getElementById('queryInput').value = query;
  if (lang === 'sql' || lang === 'cypher') runQuery();
}

async function runQuery() {
  const q = document.getElementById('queryInput').value.trim();
  const statusEl = document.getElementById('queryStatus');
  const box = document.getElementById('resultBox');
  statusEl.textContent = 'Running...';
  statusEl.className = 'meta-line';
  box.innerHTML = '';
  try {
    const endpoint = MODE === 'sql' ? '/query' : '/cypher';
    const payload = MODE === 'sql' ? { sql: q, limit: 500 } : { statement: q };
    const resp = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await resp.json();
    if (!resp.ok) {
      statusEl.textContent = 'Error ' + resp.status;
      statusEl.className = 'meta-line status-err';
      box.innerHTML = '<pre class="status-err">' + esc(data.error || JSON.stringify(data, null, 2)) + '</pre>';
      return;
    }
    statusEl.textContent = `${data.row_count} rows in ${data.duration_ms} ms` + (data.truncated ? ' (truncated)' : '');
    statusEl.className = 'meta-line status-ok';
    const cols = data.columns || [];
    const rows = data.rows || [];
    if (!cols.length) {
      box.innerHTML = '<pre>' + esc(JSON.stringify(data, null, 2)) + '</pre>';
      return;
    }
    let html = '<div class="table-wrap"><table><thead><tr>' + cols.map(c => '<th>' + esc(c) + '</th>').join('') + '</tr></thead><tbody>';
    for (const r of rows) {
      html += '<tr>' + cols.map(c => {
        const v = r[c];
        const txt = (v !== null && typeof v === 'object') ? JSON.stringify(v) : String(v ?? '');
        return '<td>' + esc(txt) + '</td>';
      }).join('') + '</tr>';
    }
    html += '</tbody></table></div>';
    box.innerHTML = html;
  } catch (err) {
    statusEl.textContent = 'Request failed';
    statusEl.className = 'meta-line status-err';
    box.innerHTML = '<pre class="status-err">' + esc(err) + '</pre>';
  }
}

function renderList() {
  if (!CATALOG) return;
  const q = document.getElementById('searchInput').value.trim().toLowerCase();
  const src = document.getElementById('sourceFilter').value;
  const layer = document.getElementById('layerFilter').value;
  const tag = document.getElementById('tagFilter').value;

  const filtered = (CATALOG.datasets || []).filter(ds => {
    if (src && ds.source !== src) return false;
    if (layer && ds.layer !== layer) return false;
    if (tag && !(ds.tags || []).includes(tag)) return false;
    if (q) {
      const text = [
        ds.id, ds.name, ds.fqn, ds.source, ds.layer, ds.kind, ds.description,
        ...(ds.tags || []),
        ...(ds.columns || []).map(c => c.name),
        ...(ds.lineage?.upstream || []),
        ...(ds.lineage?.downstream || [])
      ].join(' ').toLowerCase();
      if (!text.includes(q)) return false;
    }
    return true;
  });

  FILTERED_DATASETS = filtered;
  document.getElementById('matchCount').textContent = `Showing ${filtered.length} of ${(CATALOG.datasets || []).length} cataloged datasets`;
  const container = document.getElementById('datasetList');
  container.innerHTML = filtered.map((ds, dsIdx) => {
    const tags = (ds.tags || []).map(t => `<span class="badge tag">${esc(t)}</span>`).join('');
    const cols = (ds.columns || []).map(c => `<tr><td><code>${esc(c.name)}</code></td><td>${esc(c.type)}</td><td>${esc(c.description || '')}</td></tr>`).join('');
    const samples = (ds.sample_queries || []).map((sq, sqIdx) => {
      const canRun = (sq.language === 'sql' || sq.language === 'cypher');
      const btn = canRun
        ? `<button type="button" class="secondary run-sample-btn" data-ds-idx="${dsIdx}" data-sq-idx="${sqIdx}">Run ${esc(sq.language.toUpperCase())}</button>`
        : `<span class="badge">${esc(sq.language)}</span>`;
      return `<div class="sample-box"><strong>${esc(sq.title)}</strong>${btn}</div><pre>${esc(sq.query)}</pre>`;
    }).join('');
    const meta = [
      ds.row_count != null ? `Rows: ${ds.row_count}` : null,
      ds.file_bytes != null ? `Size: ${ds.file_bytes} B` : null,
      ds.sha256 ? `SHA-256: ${ds.sha256.slice(0, 16)}…` : null
    ].filter(Boolean).join(' · ');
    const lineageUp = (ds.lineage?.upstream || []).join(' → ');
    const lineageDown = (ds.lineage?.downstream || []).join(', ');
    return `<details class="card">
      <summary>
        <div>
          <span class="fqn">${esc(ds.fqn || ds.id)}</span>
          <div class="meta-line">${esc(ds.description || '')}</div>
        </div>
        <div>
          <span class="badge">${esc(ds.source)}</span>
          <span class="badge layer">${esc(ds.layer)}</span>
        </div>
      </summary>
      <div class="card-body">
        <div class="meta-line">${esc(meta || ds.kind)}</div>
        <div style="margin:6px 0;">${tags}</div>
        <div class="meta-line"><strong>Upstream:</strong> ${esc(lineageUp || '—')} &nbsp;|&nbsp; <strong>Downstream:</strong> ${esc(lineageDown || '—')}</div>
        ${cols ? `<div class="table-wrap" style="max-height:220px;"><table><thead><tr><th>Column / Property</th><th>Type</th><th>Notes</th></tr></thead><tbody>${cols}</tbody></table></div>` : ''}
        ${samples}
      </div>
    </details>`;
  }).join('');
}

async function init() {
  const [catResp, healthResp] = await Promise.all([fetch('/catalog'), fetch('/health')]);
  CATALOG = await catResp.json();
  const health = await healthResp.json();
  document.getElementById('authority').textContent = 'Authority Rule: ' + (CATALOG.authority_rule || 'book-src/ governs all derived artifacts.');

  const datasets = CATALOG.datasets || [];
  const sources = [...new Set(datasets.map(d => d.source))].sort();
  const layers = [...new Set(datasets.map(d => d.layer))].sort();
  const tags = [...new Set(datasets.flatMap(d => d.tags || []))].sort();

  const attachedCount = Object.values(health.catalogs || {}).filter(c => c.attached).length;
  document.getElementById('kpis').innerHTML = [
    ['Datasets', datasets.length],
    ['Sources', sources.length],
    ['Layers', layers.length],
    ['DuckDB Catalogs', attachedCount],
    ['Git Head', CATALOG.git_head || '—']
  ].map(([l, v]) => `<div class="kpi"><div class="val">${esc(v)}</div><div class="lbl">${esc(l)}</div></div>`).join('');

  const fill = (id, vals) => {
    const sel = document.getElementById(id);
    vals.forEach(v => { const o = document.createElement('option'); o.value = v; o.textContent = v; sel.appendChild(o); });
  };
  fill('sourceFilter', sources);
  fill('layerFilter', layers);
  fill('tagFilter', tags);

  const params = new URLSearchParams(window.location.search);
  const applyParam = (param, elId) => {
    const val = params.get(param);
    if (!val) return;
    const el = document.getElementById(elId);
    if (el) el.value = val;
  };
  applyParam('q', 'searchInput');
  applyParam('source', 'sourceFilter');
  applyParam('layer', 'layerFilter');
  applyParam('tag', 'tagFilter');

  ['searchInput', 'sourceFilter', 'layerFilter', 'tagFilter'].forEach(id => {
    document.getElementById(id).addEventListener('input', renderList);
    document.getElementById(id).addEventListener('change', renderList);
  });
  document.getElementById('datasetList').addEventListener('click', ev => {
    const btn = ev.target.closest('.run-sample-btn');
    if (!btn) return;
    const ds = FILTERED_DATASETS[Number(btn.dataset.dsIdx)];
    const sq = ds && (ds.sample_queries || [])[Number(btn.dataset.sqIdx)];
    if (sq) runSample(sq.language, sq.query);
  });
  renderList();
}
init();
</script>
</body>
</html>
"""


HUB_HTML = r"""<!DOCTYPE html>
<html lang="pt-BR" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Stochology · Central de Serviços</title>
<script>
(() => {
  try {
    const saved = localStorage.getItem('stochology-hub-polarity');
    if (saved === 'dark' || saved === 'light') {
      document.documentElement.setAttribute('data-theme', saved);
    }
  } catch (_) {}
})();
</script>
<style>
  /* Contrato visual Stochology (theme/book.css):
     - Unidade base: --u: 4px
     - Fios e marcas de corte (1px), nunca sombras nem vidro fosco
     - Polaridade padrão Papel (Claro) com alternância para Pedra (Escuro) na escala T3 (575 nm) */
  :root {
    --u: 4px;
    --font-serif: "Charter", "Bitstream Charter", "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
    --font-sans: "Inter", "IBM Plex Sans", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    --font-label: "JetBrains Mono", "IBM Plex Mono", "Source Code Pro", ui-monospace, Menlo, Consolas, monospace;
    --radius-sm: 2px;
    --radius: 3px;
    --rule: 1px;
    --rule-heavy: 2px;
    --tick-gap: calc(var(--u) * 2);
  }

  :root,
  html[data-theme="light"] {
    color-scheme: light;
    --canvas: #ffffff;
    --surface: #f9f8f3;
    --elevated: #f0ede4;
    --ink: #161209;
    --muted: #534e40;
    --border: #c0baaa;
    --hairline: #ddd9ce;
    --code-bg: #f2f0e9;
    --code-border: #c1bcad;
    --accent: #715900;
    --on-accent: #fdfcf8;
    --plane-v: #006876;
    --plane-e: #8c2e87;
    --plane-g: #715900;
    --ok: #11723e;
    --warn: #b54008;
    --mira-hi: #ffffff;
    --mira-mid: #cbd5e1;
    --mira-lo: #94a3b8;
    --mira-core-hi: #ffffff;
    --mira-pupil-rim: #475569;
  }

  html[data-theme="dark"] {
    color-scheme: dark;
    --canvas: #000000;
    --surface: #110e07;
    --elevated: #1d190d;
    --ink: #ebe7dc;
    --muted: #aea99a;
    --border: #3e3726;
    --hairline: #242014;
    --code-bg: #131008;
    --code-border: #373122;
    --accent: #d9ad09;
    --on-accent: #110d02;
    --plane-v: #00c9e1;
    --plane-e: #e98ce1;
    --plane-g: #d9ad09;
    --ok: #52d98c;
    --warn: #ffa14d;
    --mira-hi: #ffffff;
    --mira-mid: #cbd5e1;
    --mira-lo: #94a3b8;
    --mira-core-hi: #ffffff;
    --mira-pupil-rim: #475569;
  }

  :root:root {
    --fav-ink: var(--ink);
    --fav-eyelid-mid: var(--accent);
    --fav-frame: var(--border);
    --fav-node-bg: var(--canvas);
    --fav-well-hi: var(--elevated);
    --fav-blue: var(--plane-e);
    --fav-green: var(--plane-v);
    --fav-crimson: var(--plane-g);
    --fav-gold: var(--accent);
  }

  *, *::before, *::after { box-sizing: border-box; }

  html, body {
    margin: 0;
    padding: 0;
    min-height: 100%;
    background: var(--canvas);
    color: var(--ink);
    font-family: var(--font-sans);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }

  .sheet {
    position: relative;
    max-width: 1320px;
    margin: 0 auto;
    padding: 0 calc(var(--u) * 6) calc(var(--u) * 14);
  }

  /* Régua lateral fiel ao book.css (.stoch-margin-ruler) */
  .margin-ruler {
    display: none;
  }

  @media (min-width: 1380px) {
    .sheet {
      padding-left: calc(var(--u) * 16);
    }
    .margin-ruler {
      display: block;
      position: absolute;
      top: calc(var(--u) * 4);
      bottom: calc(var(--u) * 14);
      left: calc(var(--u) * 4);
      width: calc(var(--u) * 6);
      pointer-events: none;
      background-image:
        linear-gradient(var(--border), var(--border)),
        repeating-linear-gradient(to bottom, var(--border) 0 var(--rule), transparent var(--rule) var(--tick-gap));
      background-size: var(--rule) 100%, calc(var(--u) * 2) 100%;
      background-position: 0 0, 0 0;
      background-repeat: no-repeat, no-repeat;
      opacity: 0.72;
    }
  }

  /* Colofão superior + Cabeçalho de Instrumento */
  .colophon-top {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: calc(var(--u) * 2);
    padding: calc(var(--u) * 2.5) 0;
    border-bottom: var(--rule) solid var(--hairline);
    font-family: var(--font-label);
    font-size: 11px;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--muted);
    font-variant-numeric: tabular-nums;
  }

  .colophon-meta {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: calc(var(--u) * 3);
  }

  .colophon-sep {
    color: var(--border);
  }

  .masthead {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: calc(var(--u) * 5);
    padding: calc(var(--u) * 5) 0;
    border-bottom: var(--rule) solid var(--border);
  }

  .brand {
    display: flex;
    align-items: center;
    gap: calc(var(--u) * 4);
    min-width: 0;
  }

  .emblem-frame {
    width: 60px;
    height: 60px;
    flex-shrink: 0;
    display: grid;
    place-items: center;
    background: var(--surface);
    border: var(--rule) solid var(--border);
    border-radius: var(--radius-sm);
  }

  .emblem-frame svg {
    width: 52px;
    height: 52px;
    display: block;
  }

  .brand-kicker {
    font-family: var(--font-label);
    font-size: 11px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: calc(var(--u) * 1);
  }

  h1 {
    margin: 0;
    font-family: var(--font-serif);
    font-size: clamp(1.5rem, 1.25rem + 0.85vw, 2.05rem);
    font-weight: 700;
    line-height: 1.18;
    letter-spacing: -0.015em;
  }

  .subtitle {
    margin: calc(var(--u) * 1) 0 0;
    font-size: 0.92rem;
    color: var(--muted);
    max-width: 68ch;
  }

  .controls-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: calc(var(--u) * 2);
  }

  button, a.ctrl {
    display: inline-flex;
    align-items: center;
    gap: calc(var(--u) * 1.5);
    padding: calc(var(--u) * 1.75) calc(var(--u) * 3);
    background: var(--surface);
    color: var(--ink);
    border: var(--rule) solid var(--border);
    border-radius: var(--radius-sm);
    font-family: var(--font-label);
    font-size: 12px;
    font-weight: 600;
    line-height: 1.2;
    text-decoration: none;
    cursor: pointer;
    white-space: nowrap;
  }

  button:hover, a.ctrl:hover {
    background: var(--elevated);
    border-color: var(--ink);
  }

  button.primary {
    background: var(--accent);
    color: var(--on-accent);
    border-color: var(--accent);
  }

  button.primary:hover {
    background: var(--ink);
    color: var(--canvas);
    border-color: var(--ink);
  }

  button:focus-visible, a:focus-visible, input:focus-visible {
    outline: var(--rule-heavy) solid var(--accent);
    outline-offset: 2px;
  }

  /* Faixa de Leitura em 4 células regradas com marcas de corte */
  .readout-strip {
    position: relative;
    margin-top: calc(var(--u) * 5);
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    background: var(--surface);
    border: var(--rule) solid var(--border);
    border-radius: var(--radius-sm);
  }

  .readout-strip::before,
  .readout-strip::after {
    content: "";
    position: absolute;
    width: calc(var(--u) * 2);
    height: calc(var(--u) * 2);
    pointer-events: none;
  }

  .readout-strip::before {
    top: -4px;
    left: -4px;
    border-top: var(--rule) solid var(--ink);
    border-left: var(--rule) solid var(--ink);
  }

  .readout-strip::after {
    bottom: -4px;
    right: -4px;
    border-bottom: var(--rule) solid var(--ink);
    border-right: var(--rule) solid var(--ink);
  }

  @media (max-width: 960px) {
    .readout-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }

  @media (max-width: 560px) {
    .readout-strip { grid-template-columns: 1fr; }
  }

  .readout-cell {
    padding: calc(var(--u) * 3.5) calc(var(--u) * 4);
    border-right: var(--rule) solid var(--hairline);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: calc(var(--u) * 1.5);
    text-decoration: none;
    color: inherit;
  }

  .readout-cell:last-child {
    border-right: none;
  }

  @media (max-width: 960px) {
    .readout-cell { border-bottom: var(--rule) solid var(--hairline); }
    .readout-cell:nth-child(2n) { border-right: none; }
    .readout-cell:nth-last-child(-n+2) { border-bottom: none; }
  }

  @media (max-width: 560px) {
    .readout-cell { border-right: none; border-bottom: var(--rule) solid var(--hairline); }
    .readout-cell:last-child { border-bottom: none; }
  }

  a.readout-cell:hover {
    background: var(--elevated);
  }

  .readout-label {
    font-family: var(--font-label);
    font-size: 10.5px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted);
  }

  .readout-value-row {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: calc(var(--u) * 2);
  }

  .readout-value {
    font-family: var(--font-label);
    font-size: 1.38rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.02em;
  }

  .state-tag {
    font-family: var(--font-label);
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.06em;
    padding: 2px 6px;
    border: var(--rule) solid currentColor;
    border-radius: var(--radius-sm);
  }

  .state-tag.ok { color: var(--ok); }
  .state-tag.warn { color: var(--warn); }

  .readout-foot {
    font-family: var(--font-label);
    font-size: 11px;
    color: var(--muted);
    font-variant-numeric: tabular-nums;
  }

  /* Barra de Busca e Índices */
  .index-bar {
    margin-top: calc(var(--u) * 4);
    display: flex;
    flex-wrap: wrap;
    align-items: stretch;
    justify-content: space-between;
    gap: calc(var(--u) * 3);
    padding: calc(var(--u) * 2.5) calc(var(--u) * 3);
    background: var(--surface);
    border: var(--rule) solid var(--border);
    border-radius: var(--radius-sm);
  }

  .search-field {
    position: relative;
    flex: 1 1 280px;
    display: flex;
    align-items: center;
  }

  .search-field input {
    width: 100%;
    padding: calc(var(--u) * 1.75) calc(var(--u) * 8) calc(var(--u) * 1.75) calc(var(--u) * 2.5);
    background: var(--canvas);
    color: var(--ink);
    border: var(--rule) solid var(--border);
    border-radius: var(--radius-sm);
    font-family: var(--font-label);
    font-size: 12.5px;
  }

  .search-field input::placeholder {
    color: var(--muted);
  }

  .keycap {
    font-family: var(--font-label);
    font-size: 10.5px;
    padding: 1px 5px;
    background: var(--elevated);
    color: var(--muted);
    border: var(--rule) solid var(--border);
    border-radius: var(--radius-sm);
  }

  .search-field .keycap {
    position: absolute;
    right: calc(var(--u) * 2);
    pointer-events: none;
  }

  .cat-tabs {
    display: flex;
    flex-wrap: wrap;
    align-items: stretch;
    gap: calc(var(--u) * 1.5);
  }

  .cat-tab {
    padding: calc(var(--u) * 1.5) calc(var(--u) * 2.5);
    background: var(--canvas);
    color: var(--muted);
    border: var(--rule) solid var(--hairline);
    border-bottom: var(--rule-heavy) solid transparent;
    border-radius: var(--radius-sm);
    font-family: var(--font-label);
    font-size: 11.5px;
    font-weight: 600;
  }

  .cat-tab:hover {
    color: var(--ink);
    border-color: var(--border);
  }

  .cat-tab.active {
    color: var(--ink);
    background: var(--elevated);
    border-color: var(--border);
    border-bottom-color: var(--accent);
  }

  /* Corpo Assimétrico: Registro Principal + Coluna Marginal */
  .workspace {
    margin-top: calc(var(--u) * 5);
    display: grid;
    grid-template-columns: minmax(0, 1fr) 300px;
    gap: calc(var(--u) * 6);
    align-items: start;
  }

  @media (max-width: 1060px) {
    .workspace { grid-template-columns: 1fr; }
  }

  .reg-section + .reg-section {
    margin-top: calc(var(--u) * 6);
  }

  .reg-head {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: calc(var(--u) * 2);
    padding: 0 0 calc(var(--u) * 2) calc(var(--u) * 3);
    margin-bottom: calc(var(--u) * 2);
    border-left: var(--rule-heavy) solid var(--plane-v);
    border-bottom: var(--rule) solid var(--border);
  }

  .reg-section[data-accent="epi"] .reg-head { border-left-color: var(--plane-e); }
  .reg-section[data-accent="gov"] .reg-head { border-left-color: var(--plane-g); }

  .reg-head h2 {
    margin: 0;
    font-family: var(--font-serif);
    font-size: 1.08rem;
    font-weight: 700;
    letter-spacing: -0.01em;
  }

  .reg-count {
    font-family: var(--font-label);
    font-size: 11px;
    color: var(--muted);
    font-variant-numeric: tabular-nums;
  }

  .reg-frame {
    background: var(--canvas);
    border: var(--rule) solid var(--border);
    border-radius: var(--radius-sm);
  }

  .svc-row {
    display: grid;
    grid-template-columns: 52px minmax(0, 1.35fr) minmax(220px, 0.9fr) 156px;
    gap: calc(var(--u) * 3.5);
    padding: calc(var(--u) * 3.5) calc(var(--u) * 4);
    border-bottom: var(--rule) solid var(--hairline);
    align-items: start;
  }

  .svc-row:last-child {
    border-bottom: none;
  }

  .svc-row:hover {
    background: var(--surface);
  }

  @media (max-width: 820px) {
    .svc-row {
      grid-template-columns: 44px minmax(0, 1fr);
    }
    .svc-endpoint-col,
    .svc-action-col {
      grid-column: 2;
    }
  }

  .svc-index-col {
    font-family: var(--font-label);
    font-size: 12px;
    font-weight: 700;
    color: var(--muted);
    font-variant-numeric: tabular-nums;
    display: flex;
    align-items: center;
    gap: calc(var(--u) * 1.5);
    padding-top: 2px;
  }

  .svc-bar {
    width: 3px;
    height: 14px;
    background: var(--ok);
  }

  .svc-bar.warn {
    background: var(--warn);
  }

  .svc-title {
    font-size: 0.98rem;
    font-weight: 700;
    letter-spacing: -0.01em;
  }

  .svc-desc {
    margin: calc(var(--u) * 1) 0 0;
    font-size: 0.85rem;
    color: var(--muted);
    line-height: 1.48;
  }

  .svc-links {
    margin-top: calc(var(--u) * 2);
    display: flex;
    flex-wrap: wrap;
    gap: calc(var(--u) * 1.2) calc(var(--u) * 3);
  }

  .svc-links a {
    font-family: var(--font-label);
    font-size: 11.5px;
    color: var(--ink);
    text-decoration: underline;
    text-decoration-color: var(--border);
    text-underline-offset: 3px;
  }

  .svc-links a:hover {
    color: var(--accent);
    text-decoration-color: var(--accent);
  }

  .svc-links a[target="_blank"]::after {
    content: " ↗";
    color: var(--muted);
  }

  .svc-endpoint-col {
    display: flex;
    flex-direction: column;
    gap: calc(var(--u) * 1.5);
    min-width: 0;
  }

  .port-line {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: calc(var(--u) * 2);
  }

  .port-code {
    font-family: var(--font-label);
    font-size: 11px;
    font-weight: 700;
    padding: 1px 6px;
    background: var(--code-bg);
    border: var(--rule) solid var(--code-border);
    border-radius: var(--radius-sm);
    font-variant-numeric: tabular-nums;
  }

  .copy-inline {
    padding: 2px 7px;
    font-size: 10.5px;
    background: var(--surface);
  }

  .ep-url {
    font-family: var(--font-label);
    font-size: 11.5px;
    color: var(--ink);
    word-break: break-all;
  }

  .ep-ingress {
    font-family: var(--font-label);
    font-size: 10.5px;
    color: var(--muted);
    word-break: break-all;
  }

  .svc-action-col {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: calc(var(--u) * 2);
  }

  @media (max-width: 820px) {
    .svc-action-col {
      align-items: flex-start;
      flex-direction: row;
      flex-wrap: wrap;
      justify-content: space-between;
    }
  }

  .lat-block {
    width: 100%;
    text-align: right;
  }

  @media (max-width: 820px) {
    .lat-block { width: auto; text-align: left; }
  }

  .lat-readout {
    font-family: var(--font-label);
    font-size: 11px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
  }

  .lat-readout.ok { color: var(--ok); }
  .lat-readout.warn { color: var(--warn); }

  .lat-track {
    margin-top: 4px;
    height: 3px;
    width: 100%;
    min-width: 96px;
    background: var(--hairline);
  }

  .lat-fill {
    height: 100%;
    background: var(--ok);
  }

  .lat-fill.warn {
    background: var(--warn);
  }

  a.launch-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: calc(var(--u) * 1.5) calc(var(--u) * 3);
    background: var(--ink);
    color: var(--canvas);
    border: var(--rule) solid var(--ink);
    border-radius: var(--radius-sm);
    font-family: var(--font-label);
    font-size: 11.5px;
    font-weight: 700;
    text-decoration: none;
    white-space: nowrap;
  }

  a.launch-btn:hover {
    background: var(--accent);
    color: var(--on-accent);
    border-color: var(--accent);
  }

  /* Coluna Marginal */
  .rail {
    display: flex;
    flex-direction: column;
    gap: calc(var(--u) * 4);
  }

  .rail-panel {
    background: var(--surface);
    border: var(--rule) solid var(--border);
    border-radius: var(--radius-sm);
    padding: calc(var(--u) * 3.5);
  }

  .rail-title {
    margin: 0 0 calc(var(--u) * 2.5);
    padding-bottom: calc(var(--u) * 1.5);
    border-bottom: var(--rule) solid var(--hairline);
    font-family: var(--font-label);
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted);
  }

  .rail-list {
    list-style: none;
    margin: 0;
    padding: 0;
  }

  .rail-list li {
    border-bottom: var(--rule) solid var(--hairline);
  }

  .rail-list li:last-child {
    border-bottom: none;
  }

  .rail-link {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: calc(var(--u) * 2);
    padding: calc(var(--u) * 1.75) 0;
    text-decoration: none;
    color: var(--ink);
    font-size: 0.84rem;
  }

  .rail-link:hover {
    color: var(--accent);
  }

  .rail-link span.meta {
    font-family: var(--font-label);
    font-size: 10.5px;
    color: var(--muted);
    white-space: nowrap;
  }

  .dsn-item {
    padding: calc(var(--u) * 2) 0;
    border-bottom: var(--rule) solid var(--hairline);
  }

  .dsn-item:last-child {
    border-bottom: none;
    padding-bottom: 0;
  }

  .dsn-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: calc(var(--u) * 2);
    font-family: var(--font-label);
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 3px;
  }

  .dsn-val {
    font-family: var(--font-label);
    font-size: 11px;
    color: var(--ink);
    word-break: break-all;
  }

  .shortcuts-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: calc(var(--u) * 2);
    font-family: var(--font-label);
    font-size: 11px;
    color: var(--muted);
  }

  .empty-box {
    padding: calc(var(--u) * 8) calc(var(--u) * 4);
    text-align: center;
    background: var(--surface);
    border: var(--rule) solid var(--border);
    border-radius: var(--radius-sm);
    color: var(--muted);
  }

  footer.colophon-bottom {
    margin-top: calc(var(--u) * 10);
    padding-top: calc(var(--u) * 3.5);
    border-top: var(--rule) solid var(--border);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: calc(var(--u) * 3);
    font-family: var(--font-label);
    font-size: 11px;
    color: var(--muted);
  }

  footer code {
    font-family: var(--font-label);
    color: var(--ink);
  }
</style>
</head>
<body>
<div class="sheet">
  <div class="margin-ruler" aria-hidden="true"></div>

  <div class="colophon-top">
    <div class="colophon-meta">
      <span>STOCHOLOGY &middot; INSTRUMENTO DE ACESSO</span>
      <span class="colophon-sep">|</span>
      <span>K3S &middot; NAMESPACE STOCHOLOGY</span>
      <span class="colophon-sep">|</span>
      <span id="topCommit">REVISÃO ATIVA</span>
    </div>
    <div class="colophon-meta">
      <span id="clipboardNotice" aria-live="polite">PRONTO</span>
      <button type="button" id="themeBtn" title="Alternar polaridade Papel/Pedra (atalho: t)">POLARIDADE: PAPEL [t]</button>
    </div>
  </div>

  <header class="masthead">
    <div class="brand">
      <div class="emblem-frame" aria-hidden="true">
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" fill="none">
          <defs>
            <linearGradient id="hub-bridge-l1-l2" x1="23" y1="74" x2="51" y2="26" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="var(--fav-green)"/>
              <stop offset="55%" stop-color="var(--fav-green)"/>
              <stop offset="100%" stop-color="var(--fav-blue)"/>
            </linearGradient>
            <linearGradient id="hub-bridge-l2-l3" x1="78" y1="26" x2="105" y2="75" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="var(--fav-blue)"/>
              <stop offset="52%" stop-color="var(--fav-gold)"/>
              <stop offset="100%" stop-color="var(--fav-crimson)"/>
            </linearGradient>
            <linearGradient id="hub-bridge-l3-l1" x1="91" y1="98" x2="36" y2="98" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="var(--fav-crimson)"/>
              <stop offset="50%" stop-color="var(--fav-gold)"/>
              <stop offset="100%" stop-color="var(--fav-green)"/>
            </linearGradient>
            <linearGradient id="hub-prism-grad" x1="64" y1="24" x2="64" y2="87" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="var(--fav-blue)" stop-opacity="0.78"/>
              <stop offset="50%" stop-color="var(--fav-gold)" stop-opacity="0.88"/>
              <stop offset="100%" stop-color="var(--fav-frame)" stop-opacity="0.78"/>
            </linearGradient>
            <linearGradient id="hub-tail-fill" x1="31" y1="86" x2="96" y2="48" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="var(--fav-green)" stop-opacity="0.44"/>
              <stop offset="38%" stop-color="var(--fav-blue)" stop-opacity="0.46"/>
              <stop offset="68%" stop-color="var(--fav-gold)" stop-opacity="0.42"/>
              <stop offset="100%" stop-color="var(--fav-crimson)" stop-opacity="0.46"/>
            </linearGradient>
            <linearGradient id="hub-curve-stroke" x1="31" y1="85" x2="96" y2="84" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="var(--fav-ink)"/>
              <stop offset="45%" stop-color="var(--fav-eyelid-mid)"/>
              <stop offset="100%" stop-color="var(--fav-ink)"/>
            </linearGradient>
            <radialGradient id="hub-pupil-abyss" cx="45%" cy="42%" r="58%">
              <stop offset="0%" stop-color="#020617"/>
              <stop offset="68%" stop-color="#0f172a"/>
              <stop offset="100%" stop-color="var(--mira-pupil-rim)"/>
            </radialGradient>
            <linearGradient id="hub-mira" x1="58" y1="52" x2="84" y2="82" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="var(--mira-hi)"/>
              <stop offset="45%" stop-color="var(--mira-mid)"/>
              <stop offset="100%" stop-color="var(--mira-lo)"/>
            </linearGradient>
            <linearGradient id="hub-axes" x1="41" y1="66.65" x2="72" y2="40" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stop-color="var(--mira-lo)"/>
              <stop offset="50%" stop-color="var(--mira-mid)"/>
              <stop offset="100%" stop-color="var(--mira-hi)"/>
            </linearGradient>
            <radialGradient id="hub-gold-core" cx="38%" cy="35%" r="65%">
              <stop offset="0%" stop-color="var(--mira-core-hi)"/>
              <stop offset="35%" stop-color="var(--mira-hi)"/>
              <stop offset="100%" stop-color="var(--mira-mid)"/>
            </radialGradient>
          </defs>
          <path d="M 22.77 74.01 A 42 42 0 0 1 50.60 26.19" stroke="url(#hub-bridge-l1-l2)" stroke-width="4.4" stroke-linecap="round"/>
          <path d="M 46.92 32.93 L 51.02 26.06 L 43.36 23.74" stroke="url(#hub-bridge-l1-l2)" stroke-width="4.0" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 77.67 26.29 A 42 42 0 0 1 105.17 74.30" stroke="url(#hub-bridge-l2-l3)" stroke-width="4.4" stroke-linecap="round"/>
          <path d="M 101.18 67.75 L 105.08 74.73 L 110.91 69.26" stroke="url(#hub-bridge-l2-l3)" stroke-width="4.0" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M 91.55 97.70 A 42 42 0 0 1 36.22 97.50" stroke="url(#hub-bridge-l3-l1)" stroke-width="4.4" stroke-linecap="round"/>
          <path d="M 43.90 97.32 L 35.90 97.21 L 37.72 105.00" stroke="url(#hub-bridge-l3-l1)" stroke-width="4.0" stroke-linecap="round" stroke-linejoin="round"/>
          <polygon points="64,24 100.37,87 27.63,87" stroke="url(#hub-prism-grad)" stroke-width="2.4" stroke-dasharray="3.64 3.64" stroke-linejoin="round"/>
          <path d="M 31 85 C 40 85, 45 46, 54 46 C 63 46, 68 74, 96 84 L 96 86 L 31 86 Z" fill="url(#hub-tail-fill)"/>
          <path d="M 31 85 C 40 85, 45 46, 54 46 C 63 46, 68 74, 96 84" stroke="url(#hub-curve-stroke)" stroke-width="2.6" stroke-linecap="round"/>
          <line x1="44.3" y1="66.65" x2="59.5" y2="66.65" stroke="url(#hub-axes)" stroke-width="2.6" stroke-dasharray="3.2 2.8" stroke-linecap="round"/>
          <line x1="72" y1="43.5" x2="72" y2="53.5" stroke="url(#hub-axes)" stroke-width="2.6" stroke-dasharray="3.4 3.2" stroke-linecap="round"/>
          <line x1="72" y1="80.0" x2="72" y2="83.4" stroke="url(#hub-axes)" stroke-width="2.6" stroke-linecap="round"/>
          <circle cx="72" cy="66.65" r="7.4" fill="var(--fav-node-bg)"/>
          <circle cx="72" cy="66.65" r="6.4" fill="url(#hub-pupil-abyss)" stroke="url(#hub-mira)" stroke-width="2.4"/>
          <line x1="62.4" y1="66.65" x2="67.8" y2="66.65" stroke="url(#hub-mira)" stroke-width="2.4" stroke-linecap="round"/>
          <line x1="76.2" y1="66.65" x2="81.6" y2="66.65" stroke="url(#hub-mira)" stroke-width="2.4" stroke-linecap="round"/>
          <line x1="72" y1="57.05" x2="72" y2="62.45" stroke="url(#hub-mira)" stroke-width="2.4" stroke-linecap="round"/>
          <line x1="72" y1="70.85" x2="72" y2="76.25" stroke="url(#hub-mira)" stroke-width="2.4" stroke-linecap="round"/>
          <circle cx="72" cy="66.65" r="2.2" fill="url(#hub-gold-core)"/>
          <circle cx="64" cy="24" r="9.2" fill="var(--fav-well-hi)" stroke="var(--fav-blue)" stroke-width="3.4"/>
          <circle cx="64" cy="24" r="4.0" fill="var(--fav-blue)"/>
          <circle cx="27.63" cy="87" r="9.2" fill="var(--fav-well-hi)" stroke="var(--fav-green)" stroke-width="3.4"/>
          <circle cx="27.63" cy="87" r="4.0" fill="var(--fav-green)"/>
          <circle cx="100.37" cy="87" r="9.2" fill="var(--fav-well-hi)" stroke="var(--fav-crimson)" stroke-width="3.4"/>
          <circle cx="100.37" cy="87" r="4.0" fill="var(--fav-crimson)"/>
        </svg>
      </div>
      <div>
        <div class="brand-kicker">TRÍADE NUCLEAR &middot; PAINEL OPERACIONAL DO CLUSTER</div>
        <h1>Central de Serviços</h1>
        <p class="subtitle">Ponto único de verificação e acesso a painéis, catálogo de dados federado, OpenClaw, grafos, bancos e telemetria k3s.</p>
      </div>
    </div>

    <div class="controls-bar">
      <a class="ctrl" href="/">Catálogo &amp; SQL &rarr;</a>
      <button type="button" class="primary" id="openAllBtn">Abrir UIs Principais &nearr;</button>
      <button type="button" id="refreshBtn" title="Atualizar sondagem (atalho: r)">Atualizar [r]</button>
    </div>
  </header>

  <section class="readout-strip" aria-label="Leitura do cluster">
    <div class="readout-cell">
      <div class="readout-label">01 &middot; DISPONIBILIDADE</div>
      <div class="readout-value-row">
        <span class="readout-value" id="onlineCountVal">— / —</span>
        <span class="state-tag ok" id="onlineStateTag">SONDANDO</span>
      </div>
      <div class="readout-foot" id="onlineFoot">Verificação não compensatória dos 8 serviços</div>
    </div>

    <div class="readout-cell" title="Indicador não compensatório: pior tempo de resposta entre os serviços ativos">
      <div class="readout-label">02 &middot; PIOR LATÊNCIA</div>
      <div class="readout-value-row">
        <span class="readout-value" id="maxLatencyVal">—</span>
      </div>
      <div class="readout-foot">Limite superior em sondagem paralela</div>
    </div>

    <a class="readout-cell" href="/" title="Abrir Catálogo de Dados e Playground SQL">
      <div class="readout-label">03 &middot; CATÁLOGO DE DADOS</div>
      <div class="readout-value-row">
        <span class="readout-value" id="datasetsVal">—</span>
      </div>
      <div class="readout-foot">Bronze &rarr; Silver &rarr; Gold &middot; PostgreSQL &middot; Neo4j &rarr;</div>
    </a>

    <div class="readout-cell">
      <div class="readout-label">04 &middot; SONDAGEM UTC</div>
      <div class="readout-value-row">
        <span class="readout-value" id="checkedTimeVal">—</span>
      </div>
      <div class="readout-foot" id="topologyFoot">Atualização automática a cada 15s</div>
    </div>
  </section>

  <section class="index-bar" aria-label="Filtro e categorias">
    <div class="search-field">
      <input type="search" id="hubSearch" placeholder="Filtrar por serviço, porta, URL ou painel…" autocomplete="off">
      <span class="keycap">/</span>
    </div>
    <div class="cat-tabs" id="categoryFilters" role="tablist" aria-label="Categorias de serviços"></div>
  </section>

  <div class="workspace">
    <main id="sections" aria-label="Registro de serviços"></main>

    <aside class="rail" aria-label="Atalhos e mapa de conexões">
      <section class="rail-panel">
        <h2 class="rail-title">Painéis Diretos</h2>
        <ul class="rail-list">
          <li><a class="rail-link" href="http://127.0.0.1:3000/d/stochology-lakehouse" target="_blank" rel="noopener noreferrer"><span>Grafana &middot; Lakehouse</span><span class="meta">:3000 &nearr;</span></a></li>
          <li><a class="rail-link" href="http://127.0.0.1:3000/d/stochology-openclaw-ops" target="_blank" rel="noopener noreferrer"><span>Grafana &middot; OpenClaw Ops</span><span class="meta">:3000 &nearr;</span></a></li>
          <li><a class="rail-link" href="http://127.0.0.1:3000/d/k3s-host-optimization" target="_blank" rel="noopener noreferrer"><span>Grafana &middot; k3s &amp; Host</span><span class="meta">:3000 &nearr;</span></a></li>
          <li><a class="rail-link" href="http://127.0.0.1:5005/" target="_blank" rel="noopener noreferrer"><span>NeoDash &middot; Atlas 35 Ordens</span><span class="meta">:5005 &nearr;</span></a></li>
          <li><a class="rail-link" href="http://127.0.0.1:18789/" target="_blank" rel="noopener noreferrer"><span>OpenClaw Control UI</span><span class="meta">:18789 &nearr;</span></a></li>
          <li><a class="rail-link" href="/"><span>Catálogo &amp; Playground SQL</span><span class="meta">:8088 &rarr;</span></a></li>
        </ul>
      </section>

      <section class="rail-panel">
        <h2 class="rail-title">Conexões de Dados</h2>
        <div class="dsn-item">
          <div class="dsn-head"><span>PostgreSQL 17 + pgvector</span><button type="button" class="copy-inline" data-copy="postgresql://stochology@127.0.0.1:5432/stochology">Copiar</button></div>
          <div class="dsn-val">postgresql://stochology@127.0.0.1:5432/stochology</div>
        </div>
        <div class="dsn-item">
          <div class="dsn-head"><span>Neo4j 5 Bolt</span><button type="button" class="copy-inline" data-copy="bolt://127.0.0.1:7687">Copiar</button></div>
          <div class="dsn-val">bolt://127.0.0.1:7687</div>
        </div>
        <div class="dsn-item">
          <div class="dsn-head"><span>Gateway OpenAPI 3.1</span><button type="button" class="copy-inline" data-copy="http://127.0.0.1:8088/openapi.json">Copiar</button></div>
          <div class="dsn-val">http://127.0.0.1:8088/openapi.json</div>
        </div>
      </section>

      <section class="rail-panel">
        <h2 class="rail-title">Atalhos de Teclado</h2>
        <div class="shortcuts-grid">
          <div><span class="keycap">/</span> buscar</div>
          <div><span class="keycap">r</span> sondar</div>
          <div><span class="keycap">t</span> papel / pedra</div>
          <div><span class="keycap">Esc</span> limpar</div>
        </div>
      </section>
    </aside>
  </div>

  <footer class="colophon-bottom">
    <div>Autoridade: <code>book-src/</code> governa todos os artefatos derivados &middot; Gateway de consulta estritamente somente-leitura</div>
    <div>ESCALA T3 (575 nm) &middot; M<sub>Leontief</sub> = min(E, V, G)</div>
  </footer>
</div>

<script>
const SECTION_ORDER = [
  { key: 'Dashboards & Observability', num: 'I', title: 'Painéis & Observabilidade', accent: 'vital' },
  { key: 'AI & Data Catalog', num: 'II', title: 'IA & Catálogo de Dados', accent: 'epi' },
  { key: 'Databases & Telemetry', num: 'III', title: 'Bancos de Dados & Telemetria', accent: 'gov' }
];

const PT_DESC = {
  grafana: '3 painéis provisionados (Lakehouse, OpenClaw Logs & Ops, Otimização k3s & Host) sobre 5 fontes de dados.',
  neodash: 'Atlas interativo em 4 páginas (28 painéis) para as 35 Ordens, DAG G1, J(7,3), Sítios T1–T7 e provas Lean 4.',
  openclaw: 'Gateway OpenClaw 2026.12.8 (10 agentes importados, .agents/skills, Portals e nó de execução no host).',
  neo4j: 'Grafo de propriedades Neo4j 5 Community (Bolt na :7687 e HTTP Query API v2 na :7474).',
  prometheus: 'TSDB de 15d coletando node-exporter, kube-state-metrics, kubelet cAdvisor, Loki, Alloy e self-metrics.',
  loki: 'Agregação de logs recebendo registros JSONL redigidos do OpenClaw via Alloy (consulta pelo Grafana Explore).',
  postgres: 'postgresql://stochology@127.0.0.1:5432/stochology (silver.*, gold.*, meta.*, ops.*, índice vetorial HNSW e GIN FTS).'
};

const PT_LINKS = {
  'Home': 'Início',
  'Lakehouse': 'Lakehouse',
  'OpenClaw Ops': 'OpenClaw Ops',
  'k3s Optimization': 'Otimização k3s',
  'Open NeoDash': 'Abrir NeoDash',
  'Control UI': 'Control UI',
  'Healthz': 'Healthz',
  'Data Catalog UI': 'Catálogo Web',
  'catalog.json': 'catalog.json',
  'OpenAPI 3.1': 'OpenAPI 3.1',
  'Neo4j Browser': 'Neo4j Browser',
  'Graph UI': 'Consola PromQL',
  'Targets': 'Alvos (Targets)',
  'Ready': 'Prontidão',
  'Grafana Explore': 'Grafana Explore',
  'Inspect via Catalog': 'Inspecionar no Catálogo'
};

let LAST_DATA = null;
let LAST_SERVICES = [];
let ACTIVE_CAT = 'ALL';
let SEARCH_QUERY = '';

function esc(s) {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function applyPolarity(theme) {
  const next = theme === 'dark' ? 'dark' : 'light';
  document.documentElement.setAttribute('data-theme', next);
  try { localStorage.setItem('stochology-hub-polarity', next); } catch (_) {}
  const btn = document.getElementById('themeBtn');
  if (btn) {
    btn.textContent = next === 'dark' ? 'POLARIDADE: PEDRA [t]' : 'POLARIDADE: PAPEL [t]';
  }
}

function initPolarity() {
  let initial = 'light';
  try {
    const saved = localStorage.getItem('stochology-hub-polarity');
    if (saved === 'dark' || saved === 'light') initial = saved;
  } catch (_) {}
  applyPolarity(initial);
}

function renderFilters() {
  const wrap = document.getElementById('categoryFilters');
  const counts = { ALL: LAST_SERVICES.length };
  SECTION_ORDER.forEach((sec) => { counts[sec.key] = 0; });
  LAST_SERVICES.forEach((s) => {
    const c = s.category || 'Other';
    counts[c] = (counts[c] || 0) + 1;
  });

  const tabs = [{ key: 'ALL', label: 'Todos' }].concat(
    SECTION_ORDER.filter((sec) => counts[sec.key] > 0).map((sec) => ({
      key: sec.key,
      label: sec.num + ' · ' + sec.title
    }))
  );

  wrap.innerHTML = tabs.map((t) => {
    const active = ACTIVE_CAT === t.key ? ' active' : '';
    return (
      '<button type="button" class="cat-tab' + active + '" data-cat="' + esc(t.key) + '">' +
        esc(t.label) + ' (' + esc(counts[t.key] || 0) + ')' +
      '</button>'
    );
  }).join('');
}

function serviceMatches(svc) {
  if (ACTIVE_CAT !== 'ALL' && svc.category !== ACTIVE_CAT) return false;
  if (!SEARCH_QUERY) return true;
  const ptDesc = svc.id === 'query-gateway'
    ? 'catálogo de dados ' + (LAST_DATA ? LAST_DATA.dataset_count : 78) + ' datasets duckdb sql cypher'
    : (PT_DESC[svc.id] || '');
  const hay = [
    svc.id, svc.name, svc.category, svc.port, svc.description, ptDesc, svc.url, svc.ingress_url,
    ...(svc.links || []).map((l) => l.label + ' ' + (PT_LINKS[l.label] || '') + ' ' + l.url)
  ].filter(Boolean).join(' ').toLowerCase();
  return hay.includes(SEARCH_QUERY);
}

function getDescription(svc) {
  if (svc.id === 'query-gateway') {
    const count = LAST_DATA && LAST_DATA.dataset_count != null ? LAST_DATA.dataset_count : 78;
    return 'Catálogo de Dados (' + count + ' datasets) e playground federado somente-leitura em DuckDB SQL + Cypher.';
  }
  return PT_DESC[svc.id] || svc.description || '';
}

function renderRows() {
  const filtered = LAST_SERVICES.filter(serviceMatches);
  const container = document.getElementById('sections');

  if (!filtered.length) {
    container.innerHTML =
      '<div class="empty-box">' +
        '<div style="font-weight:700;color:var(--ink);">Nenhum serviço corresponde ao filtro atual</div>' +
        '<div style="margin:6px 0 14px;font-size:0.86rem;">Limpe a busca ou retorne à visão completa do registro.</div>' +
        '<button type="button" id="clearFilterBtn">Limpar filtros</button>' +
      '</div>';
    const clr = document.getElementById('clearFilterBtn');
    if (clr) {
      clr.addEventListener('click', () => {
        ACTIVE_CAT = 'ALL';
        SEARCH_QUERY = '';
        document.getElementById('hubSearch').value = '';
        renderFilters();
        renderRows();
      });
    }
    return;
  }

  const maxLat = Math.max(Number((LAST_DATA && LAST_DATA.max_latency_ms) || 1), 1);
  const indexMap = {};
  LAST_SERVICES.forEach((s, i) => {
    indexMap[s.id] = String(i + 1).padStart(2, '0');
  });

  const grouped = {};
  filtered.forEach((s) => {
    const c = s.category || 'Other';
    if (!grouped[c]) grouped[c] = [];
    grouped[c].push(s);
  });

  const orderedSections = SECTION_ORDER.filter((sec) => grouped[sec.key] && grouped[sec.key].length);
  Object.keys(grouped).forEach((c) => {
    if (!SECTION_ORDER.some((sec) => sec.key === c)) {
      orderedSections.push({ key: c, num: '—', title: c, accent: 'vital' });
    }
  });

  container.innerHTML = orderedSections.map((sec) => {
    const rowsHtml = grouped[sec.key].map((s) => {
      const idxLabel = indexMap[s.id] || '00';
      const barCls = s.ok ? 'svc-bar' : 'svc-bar warn';
      const latVal = s.latency_ms != null ? Number(s.latency_ms) : 0;
      const latPct = s.ok ? Math.min(100, Math.max(6, Math.round((latVal / maxLat) * 100))) : 100;
      const statusTxt = s.ok ? ('OK &middot; ' + latVal.toFixed(1) + ' ms') : 'VERIFICAR';
      const statusCls = s.ok ? 'ok' : 'warn';

      const linksHtml = (s.links || []).map((lk) => {
        const external = !lk.url.startsWith('/');
        const target = external ? ' target="_blank" rel="noopener noreferrer"' : '';
        const lbl = PT_LINKS[lk.label] || lk.label;
        return '<a href="' + esc(lk.url) + '"' + target + '>' + esc(lbl) + '</a>';
      }).join('');

      const primaryLink = (s.links && s.links[0] && s.links[0].url) || s.url;
      const primaryExternal = !String(primaryLink).startsWith('/');
      const launchTarget = primaryExternal ? ' target="_blank" rel="noopener noreferrer"' : '';
      const launchLabel = primaryExternal ? 'Abrir &nearr;' : 'Abrir &rarr;';

      const ingressLine = s.ingress_url
        ? '<div class="ep-ingress">Ingress: ' + esc(s.ingress_url) + '</div>'
        : '<div class="ep-ingress">Conexão direta local (loopback)</div>';

      return (
        '<article class="svc-row" data-service-id="' + esc(s.id) + '">' +
          '<div class="svc-index-col"><span class="' + barCls + '" aria-hidden="true"></span><span>' + esc(idxLabel) + '</span></div>' +
          '<div>' +
            '<div class="svc-title">' + esc(s.name) + '</div>' +
            '<p class="svc-desc">' + esc(getDescription(s)) + '</p>' +
            '<div class="svc-links">' + linksHtml + '</div>' +
          '</div>' +
          '<div class="svc-endpoint-col">' +
            '<div class="port-line">' +
              '<span class="port-code">' + esc(s.port || '—') + '</span>' +
              '<button type="button" class="copy-inline" data-copy="' + esc(s.url) + '">Copiar</button>' +
            '</div>' +
            '<div class="ep-url">' + esc(s.url) + '</div>' +
            ingressLine +
          '</div>' +
          '<div class="svc-action-col">' +
            '<div class="lat-block">' +
              '<div class="lat-readout ' + statusCls + '">' + statusTxt + '</div>' +
              '<div class="lat-track" aria-hidden="true"><div class="lat-fill ' + statusCls + '" style="width:' + latPct + '%"></div></div>' +
            '</div>' +
            '<a class="launch-btn" href="' + esc(primaryLink) + '"' + launchTarget + '>' + launchLabel + '</a>' +
          '</div>' +
        '</article>'
      );
    }).join('');

    return (
      '<section class="reg-section" data-accent="' + esc(sec.accent) + '" aria-label="' + esc(sec.title) + '">' +
        '<div class="reg-head">' +
          '<h2>' + esc(sec.num) + ' &middot; ' + esc(sec.title) + '</h2>' +
          '<span class="reg-count">' + grouped[sec.key].length + (grouped[sec.key].length === 1 ? ' serviço' : ' serviços') + '</span>' +
        '</div>' +
        '<div class="reg-frame">' + rowsHtml + '</div>' +
      '</section>'
    );
  }).join('');
}

function renderHub(data) {
  LAST_DATA = data;
  LAST_SERVICES = data.services || [];

  const allOk = Number(data.online_count) === Number(data.total_count) && Number(data.total_count) > 0;
  document.getElementById('onlineCountVal').textContent = data.online_count + ' / ' + data.total_count;
  const tag = document.getElementById('onlineStateTag');
  tag.textContent = allOk ? 'NOMINAL' : 'VERIFICAR';
  tag.className = 'state-tag ' + (allOk ? 'ok' : 'warn');

  const latTxt = data.max_latency_ms != null ? Number(data.max_latency_ms).toFixed(1) + ' ms' : '—';
  document.getElementById('maxLatencyVal').textContent = latTxt;
  document.getElementById('datasetsVal').textContent = String(data.dataset_count ?? '—') + ' datasets';

  let utcTime = 'n/a';
  if (data.checked_at_utc) {
    const m = String(data.checked_at_utc).match(/T(\d{2}:\d{2}:\d{2})/);
    utcTime = m ? m[1] + ' UTC' : data.checked_at_utc;
  }
  document.getElementById('checkedTimeVal').textContent = utcTime;

  const uiCount = LAST_SERVICES.filter((s) => s.primary_ui).length;
  const backendCount = LAST_SERVICES.length - uiCount;
  document.getElementById('topologyFoot').textContent = uiCount + ' interfaces web · ' + backendCount + ' bases · auto 15s';
  document.getElementById('topCommit').textContent = data.git_head ? 'COMMIT ' + data.git_head : 'CLUSTER ATIVO';

  renderFilters();
  renderRows();
}

async function copyEndpoint(text, btn) {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
    } else {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
    }
    if (btn) {
      const prev = btn.textContent;
      btn.textContent = 'Copiado';
      setTimeout(() => { btn.textContent = prev; }, 1400);
    }
    const notice = document.getElementById('clipboardNotice');
    if (notice) notice.textContent = 'COPIADO: ' + text;
  } catch (_) {
    const notice = document.getElementById('clipboardNotice');
    if (notice) notice.textContent = text;
  }
}

async function refreshHub() {
  const btn = document.getElementById('refreshBtn');
  if (btn) btn.textContent = 'Sondando…';
  try {
    const res = await fetch('/services', { cache: 'no-store' });
    const data = await res.json();
    renderHub(data);
  } catch (err) {
    document.getElementById('onlineStateTag').textContent = 'ERRO';
    document.getElementById('onlineStateTag').className = 'state-tag warn';
    document.getElementById('onlineFoot').textContent = 'Falha na sondagem: ' + err;
  } finally {
    if (btn) btn.textContent = 'Atualizar [r]';
  }
}

document.getElementById('refreshBtn').addEventListener('click', refreshHub);

document.getElementById('themeBtn').addEventListener('click', () => {
  const cur = document.documentElement.getAttribute('data-theme') || 'light';
  applyPolarity(cur === 'dark' ? 'light' : 'dark');
});

document.getElementById('openAllBtn').addEventListener('click', () => {
  const targets = LAST_SERVICES.filter((s) => s.primary_ui && s.url && s.url.startsWith('http'));
  targets.forEach((s) => window.open(s.url, '_blank', 'noopener,noreferrer'));
  const notice = document.getElementById('clipboardNotice');
  if (notice) notice.textContent = 'ABERTAS ' + targets.length + ' INTERFACES';
});

document.getElementById('hubSearch').addEventListener('input', (ev) => {
  SEARCH_QUERY = String(ev.target.value || '').trim().toLowerCase();
  renderRows();
});

document.getElementById('categoryFilters').addEventListener('click', (ev) => {
  const tab = ev.target.closest('.cat-tab');
  if (!tab) return;
  ACTIVE_CAT = tab.dataset.cat || 'ALL';
  renderFilters();
  renderRows();
});

document.addEventListener('click', (ev) => {
  const copyBtn = ev.target.closest('[data-copy]');
  if (!copyBtn) return;
  const val = copyBtn.dataset.copy;
  if (val) copyEndpoint(val, copyBtn);
});

document.addEventListener('keydown', (ev) => {
  const tag = (document.activeElement && document.activeElement.tagName) || '';
  const typing = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT';
  if (ev.key === '/' && !typing) {
    ev.preventDefault();
    document.getElementById('hubSearch').focus();
  } else if (ev.key === 'Escape') {
    const inp = document.getElementById('hubSearch');
    if (inp.value || ACTIVE_CAT !== 'ALL') {
      inp.value = '';
      SEARCH_QUERY = '';
      ACTIVE_CAT = 'ALL';
      renderFilters();
      renderRows();
    }
    inp.blur();
  } else if (!typing && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
    if (ev.key === 'r' || ev.key === 'R') refreshHub();
    if (ev.key === 't' || ev.key === 'T') {
      const cur = document.documentElement.getAttribute('data-theme') || 'light';
      applyPolarity(cur === 'dark' ? 'light' : 'dark');
    }
  }
});

initPolarity();
refreshHub();
setInterval(refreshHub, 15000);
</script>
</body>
</html>
"""

class QueryGatewayHandler(BaseHTTPRequestHandler):
    server_version = "StochologyQueryGateway/1.0"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        print(f"{ts} {self.address_string()} {format % args}", flush=True)

    def _send_cors(self) -> None:
        origin = (self.headers.get("Origin") or "").strip()
        if origin and is_allowed_cors_origin(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Accept")

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors()
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, status: int, content: str) -> None:
        body = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors()
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0 or length > MAX_BODY_BYTES:
            raise ValueError(f"Request body must be between 1 and {MAX_BODY_BYTES} bytes.")
        raw = self.rfile.read(length)
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON request body must be an object.")
        return data

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors()
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = urllib.parse.parse_qs(parsed.query)

        with _HANDLER_SEMAPHORE:
            try:
                if path == "/":
                    self._send_html(HTTPStatus.OK, CATALOG_HTML)
                    return

                if path == "/hub":
                    self._send_html(HTTPStatus.OK, HUB_HTML)
                    return

                if path == "/services":
                    self._send_json(HTTPStatus.OK, probe_stack_services())
                    return

                if path == "/health":
                    self._send_json(HTTPStatus.OK, get_health_status())
                    return

                if path == "/catalogs":
                    self._send_json(HTTPStatus.OK, inspect_live_catalogs())
                    return

                if path == "/catalog":
                    self._send_json(HTTPStatus.OK, _CATALOG_CACHE.get())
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
                    self._send_json(HTTPStatus.OK, res)
                    return

                if path.startswith("/catalog/"):
                    dataset_id = urllib.parse.unquote(path[len("/catalog/") :])
                    cat = _CATALOG_CACHE.get()
                    for ds in cat.get("datasets") or []:
                        if ds.get("id") == dataset_id or ds.get("fqn") == dataset_id:
                            self._send_json(HTTPStatus.OK, ds)
                            return
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Dataset '{dataset_id}' not found."})
                    return

                if path == "/openapi.json":
                    self._send_json(HTTPStatus.OK, build_openapi_spec())
                    return

                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown path: {path}"})
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": _sanitize_error(str(exc))})

    def do_POST(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path.rstrip("/")

        with _HANDLER_SEMAPHORE:
            try:
                body = self._read_json_body()
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": _sanitize_error(str(exc))})
                return

            if path == "/query":
                try:
                    sql = body.get("sql", "")
                    limit = body.get("limit", DEFAULT_ROW_LIMIT)
                    result = execute_federated_sql(sql, limit=limit)
                    self._send_json(HTTPStatus.OK, result)
                except TimeoutError as exc:
                    self._send_json(HTTPStatus.GATEWAY_TIMEOUT, {"error": _sanitize_error(str(exc))})
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": _sanitize_error(str(exc))})
                except duckdb.Error as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": _sanitize_error(str(exc))})
                except Exception as exc:
                    self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": _sanitize_error(str(exc))})
                return

            if path == "/cypher":
                try:
                    stmt = body.get("statement", "")
                    params = body.get("parameters")
                    result = execute_readonly_cypher(stmt, parameters=params)
                    self._send_json(HTTPStatus.OK, result)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": _sanitize_error(str(exc))})
                except Exception as exc:
                    self._send_json(HTTPStatus.BAD_GATEWAY, {"error": _sanitize_error(str(exc))})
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
