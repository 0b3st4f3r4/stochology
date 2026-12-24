# Stochology Lightweight Research Stack (`tools/stack`)

Single Docker Compose stack (`tools/stack/compose.yaml`) replacing the retired `k3s`/Helm/Traefik/Loki/VictoriaMetrics stack. See [`HUB.md`](./HUB.md) for the Services Hub UI (`http://127.0.0.1:8088/`), Data Catalog, and read-only SQL API.

| Service | Runtime / Image | Default | Loopback Port (`127.0.0.1`) | Resource Cap |
| :--- | :--- | :--- | :--- | :--- |
| **PostgreSQL 17 + pgvector** | `pgvector/pgvector:pg17` | Always on | `5432` | `512m` / `1.0` CPU |
| **Federated Query Gateway & Hub** | Local build (`Dockerfile.gateway`, `python:3.12-slim` + preinstalled `duckdb==1.5.5` & `postgres`/`sqlite` extensions) | Always on | `8088` | `384m` / `1.0` CPU |
| **Grafana OSS** | `grafana/grafana-oss:latest` (`yesoreyeram-infinity-datasource`) | Optional (`--dashboards` / `--all`, profile `dashboards`) | `3000` | `512m` / `1.0` CPU |
| **OpenClaw Gateway (native)** | Native host process (existing `tools/stack/stack.sh` flow) | Optional / auto-detected (`OPENCLAW_ENABLED=auto`) | `18789` | Host-managed |
| **OpenClaw Gateway (Docker)** | `ghcr.io/openclaw/openclaw:2026.12.8` via separate `compose.openclaw.yaml` | Opt-in (`tools/stack/openclaw_compose.sh up`) | `18789` | `2g` / `2.0` CPU |

All containers bind strictly to `127.0.0.1`, use `restart: "no"` (on-demand per session), and never open the browser automatically on `up`.

## Persistence & Artifacts

- **Stateful data (`HOST_DATA_ROOT`):**
  - Linux: `${XDG_DATA_HOME:-~/.local/share}/stochology-stack/{postgres/pgdata,grafana/data}`
  - macOS: `~/Library/Application Support/stochology-stack/{postgres/pgdata,grafana/data}`
  - Protected from `cargo clean` and `target/` cleanup.
- **Rebuildable Lakehouse artifacts (`LAKEHOUSE_BUILD_DIR`):**
  - Default: `target/lakehouse/` (`catalog.duckdb`, `bronze/`/`silver/`/`gold/` Parquet, `data-catalog.json`, `DATA_CATALOG.md`, `postgres/` DDL/CSVs).
- **Optional Review Blackboard (`STOCHOLOGY_REVIEW_ROOT`):**
  - Default: `~/stochology-review/blackboard/book_review.sqlite` (mounted read-only when present; falls back to an empty directory under `HOST_DATA_ROOT/.empty-blackboard` without mutating `~/stochology-review`).

## Usage

```bash
# Validate shell syntax, YAML, JSON dashboards, and Compose config
tools/stack/stack.sh lint

# Start minimal core (postgres + query-gateway), rebuild/seed Lakehouse + Data Catalog
tools/stack/stack.sh up

# Include optional Grafana OSS dashboards (Lakehouse Overview + OpenClaw Ops)
tools/stack/stack.sh up --dashboards

# Skip auto-seeding or opt into silver.chunks embeddings
tools/stack/stack.sh up --no-seed
tools/stack/stack.sh seed --embed

# Inspect status, logs, or open UIs manually
tools/stack/stack.sh status
tools/stack/stack.sh logs query-gateway
tools/stack/stack.sh open
tools/stack/stack.sh open all

# Interactive SQL helpers
tools/stack/stack.sh psql
tools/stack/stack.sh duckdb "SELECT * FROM graph.v_topology_summary;"

# Stop containers (preserves all persistent data and target/lakehouse artifacts)
tools/stack/stack.sh down
```

## Prerequisites

- Docker Engine + Docker Compose v2 (`docker compose`).
  - Ubuntu/Debian: `sudo apt-get install -y docker-compose-v2` (remove any broken symlink at `~/.docker/cli-plugins/docker-compose` if switching from Rancher Desktop).
  - macOS: OrbStack, Colima, or Docker Desktop.
- OpenClaw can run natively on the host (`tools/stack/stack.sh bootstrap` renders portable templates and prunes retired portal IDs such as `stochology-loki` and `stochology-prometheus`) or on demand in Docker via the separate `tools/stack/compose.openclaw.yaml` / `tools/stack/openclaw_compose.sh` wrapper (leaves `compose.yaml` untouched).

### Optional Containerized OpenClaw (`openclaw_compose.sh`)

```bash
# Validate shell syntax, compose.openclaw.yaml invariants, and Compose config (uses dummy env vars)
tools/stack/openclaw_compose.sh lint

# Bootstrap runtime config under $HOST_DATA_ROOT/openclaw-docker, inject DeepSeek key from $DSH_HOME/.credentials.yaml, and start gateway
tools/stack/openclaw_compose.sh up

# Check status, logs, or run hybrid DeepSeek smoke probes (deepseek-flash + deepseek-v4-pro)
tools/stack/openclaw_compose.sh status
tools/stack/openclaw_compose.sh logs 100
tools/stack/openclaw_compose.sh smoke

# Invoke an agent with a prompt file (streamed via --message-file -) or translate one book-src file
tools/stack/openclaw_compose.sh agent edition-translator deepseek/deepseek-flash /path/to/prompt.md
tools/stack/openclaw_compose.sh translate-file pt-BR 01-deciding-before-the-verdict.md

# Stop container (preserves runtime dir and token)
tools/stack/openclaw_compose.sh down
```

- Container binds `--bind lan` on internal `0.0.0.0:18789`, while Docker publishes strictly to `127.0.0.1:${OPENCLAW_PORT:-18789}:18789` with `restart: "no"`, `mem_limit: 2g`, and `cpus: 2.0`.
- `DEEPSEEK_API_KEY` is read strictly at runtime from `$DSH_HOME/.credentials.yaml` (`refs.DEEPSEEK_API_KEY`) into process env without logging or writing it inside the repository, and `OPENCLAW_GATEWAY_TOKEN` is persisted with mode `0600` under `${OPENCLAW_RUNTIME_DIR}/.gateway-token`.
- Hybrid routing configures `https://api.deepseek.com/v1` (`openai-completions`) with `deepseek/deepseek-flash` (default and `edition-translator`, `thinkingDefault: "low"`) and `deepseek/deepseek-v4-pro` (`ai-pattern-auditor`, `main`, `manuscript-editor`, `thinkingDefault: "medium"`).

## Security

- Loopback-only host ports (`127.0.0.1`).
- Read-only SQL AST guard + DuckDB sandbox lock in `tools/stack/gateway/query_gateway.py`.
- `migrate_blackboard_to_pg.py` and `sync_openclaw_ops.py` open SQLite stores strictly read-only (`mode=ro`) and redact secrets before PostgreSQL writes.
