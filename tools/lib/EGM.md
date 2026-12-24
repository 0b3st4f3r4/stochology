# Shared Shell Helpers (`tools/lib`)

## Overview

Shared POSIX/Bash helper functions for Docker lifecycle checks, destructive path safety validation, and streaming CSV data into PostgreSQL via `\copy FROM STDIN`.

## Interface

- `[docker_common.sh:require_docker]` — shell function verifying `docker` CLI presence in `PATH` and Docker daemon reachability.
- `[docker_common.sh:container_exists]` — shell function taking a container name (`$1`) and checking exact match against `docker ps -a --format '{{.Names}}'`.
- `[docker_common.sh:container_running]` — shell function taking a container name (`$1`) and checking exact match against `docker ps --format '{{.Names}}'`.
- `[docker_common.sh:assert_safe_data_root]` — shell function taking `data_root` (`$1`) and `repo_root` (`$2`) to validate path safety before removal.
- `[postgres_load_stream.sh:emit_postgres_copy_stream]` — shell function taking `pg_dir` (`$1`) to emit a PostgreSQL `TRUNCATE TABLE` + `\copy FROM STDIN` stream for tables listed in `$pg_dir/tables.txt`.

## Invariants

- `require_docker` requires `docker` in `PATH` (`command -v docker`) and a reachable daemon (`docker info`), exiting with code `1` otherwise (`[docker_common.sh:require_docker]`).
- `assert_safe_data_root` requires `data_root` (`$1`) to be non-empty, start with `/`, not equal `.` or `..`, not contain `..`, and not resolve via `realpath -m` to `/`, `${HOME:-/}`, or `repo_root` (`$2`), exiting with code `1` otherwise (`[docker_common.sh:assert_safe_data_root]`).
- `emit_postgres_copy_stream` requires `$pg_dir/tables.txt` to exist as a regular file (returning `1` otherwise), skips empty lines, parses `schema.tbl` into `"$schema"."$tbl"` mapped to `$pg_dir/csv/${schema}__${tbl}.csv`, strips `\r` and outer double quotes from CSV header column names while escaping internal `"` as `""`, and appends a trailing newline before `\.` if a non-empty CSV file lacks one (`[postgres_load_stream.sh:emit_postgres_copy_stream]`).

## Side Effects

- `require_docker` invokes `command -v docker` and `docker info`, writing errors to stderr and calling `exit 1` on failure (`[docker_common.sh:require_docker]`).
- `container_exists` and `container_running` invoke `docker ps -a` / `docker ps` piped to `grep -Fxq` (`[docker_common.sh:container_exists]`, `[docker_common.sh:container_running]`).
- `assert_safe_data_root` invokes `realpath -m`, writing errors to stderr and calling `exit 1` on validation failure (`[docker_common.sh:assert_safe_data_root]`).
- `emit_postgres_copy_stream` reads `$pg_dir/tables.txt` and `$pg_dir/csv/${schema}__${tbl}.csv` from disk, writing `TRUNCATE TABLE`, `\copy` statements, CSV payloads, and `\.` terminators to stdout, and writing errors to stderr if `tables.txt` is missing (`[postgres_load_stream.sh:emit_postgres_copy_stream]`).

## Verification

- Run: `ruff check tools/`
- Run: `python3 -m coverage run -m unittest discover -s tools -p "test_*.py" && python3 -m coverage report`
