#!/usr/bin/env bash
set -euo pipefail
umask 077

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
COMPOSE_FILE="$SCRIPT_DIR/compose.openclaw.yaml"
PROJECT_NAME="${OPENCLAW_PROJECT_NAME:-stochology-openclaw}"
CONTAINER_NAME="${OPENCLAW_CONTAINER_NAME:-stochology-openclaw}"
source "$REPO_ROOT/tools/lib/docker_common.sh"

HOST_OS="$(uname -s)"
HOST_UID="$(id -u)"
HOST_GID="$(id -g)"

DSH_HOME="${DSH_HOME:-$HOME/.dsh}"
if [[ "$HOST_OS" == "Darwin" ]]; then
  HOST_DATA_ROOT="${HOST_DATA_ROOT:-$HOME/Library/Application Support/stochology-stack}"
else
  HOST_DATA_ROOT="${HOST_DATA_ROOT:-${XDG_DATA_HOME:-$HOME/.local/share}/stochology-stack}"
fi
OPENCLAW_RUNTIME_DIR="${OPENCLAW_RUNTIME_DIR:-$HOST_DATA_ROOT/openclaw-docker}"
OPENCLAW_PORT="${OPENCLAW_PORT:-18789}"
OPENCLAW_IMAGE="${OPENCLAW_IMAGE:-ghcr.io/openclaw/openclaw:2026.12.8}"

FLASH_MODEL="deepseek/deepseek-flash"
PRO_MODEL="deepseek/deepseek-v4-pro"

usage() {
  cat <<'EOF'
Usage: tools/stack/openclaw_compose.sh <command> [args]

Manage the containerized OpenClaw 2026.12.8 gateway (loopback-only on 127.0.0.1)
configured with DeepSeek V4.1 Flash / V4 Pro hybrid routing:

Commands:
  up                   Bootstrap runtime config, overlay DeepSeek/container settings, and start gateway
  down                 Stop and remove the OpenClaw container (preserves OPENCLAW_RUNTIME_DIR)
  status               Show container status, runtime paths, and /healthz reachability
  logs [tail]          Show last N log lines from openclaw-gateway (default: 100)
  smoke                Run minimal echo checks for edition-translator (flash) and ai-pattern-auditor (v4-pro)
  agent <agent_id> <model> <prompt_file> [session_id]
                       Run an agent turn via stdin (--message-file -) and emit JSON output
  translate-file <lang> <rel_path>
                       Translate one book-src/<rel_path> file with edition-translator (deepseek-flash)
  lint                 Validate shell syntax, compose.openclaw.yaml safety invariants, and Compose config
  help                 Show this help message

Environment overrides:
  DSH_HOME               (default: $HOME/.dsh; reads refs.DEEPSEEK_API_KEY from .credentials.yaml at runtime)
  HOST_DATA_ROOT         (Linux: ${XDG_DATA_HOME:-$HOME/.local/share}/stochology-stack)
  OPENCLAW_RUNTIME_DIR   (default: $HOST_DATA_ROOT/openclaw-docker)
  OPENCLAW_PORT          (default: 18789; always bound strictly to 127.0.0.1)
  OPENCLAW_IMAGE         (default: ghcr.io/openclaw/openclaw:2026.12.8)
EOF
}

require_compose() {
  require_docker
  if ! docker compose version >/dev/null 2>&1; then
    echo "Error: 'docker compose' plugin is not available." >&2
    exit 1
  fi
}

validate_port() {
  if [[ ! "$OPENCLAW_PORT" =~ ^[0-9]+$ ]] || (( 10#$OPENCLAW_PORT < 1 || 10#$OPENCLAW_PORT > 65535 )); then
    echo "Error: invalid OPENCLAW_PORT='$OPENCLAW_PORT' (expected integer in 1..65535)." >&2
    exit 1
  fi
}

export_base_env() {
  validate_port
  export HOST_UID HOST_GID REPO_ROOT OPENCLAW_RUNTIME_DIR OPENCLAW_PORT OPENCLAW_IMAGE
}

export_placeholder_env() {
  export_base_env
  export DEEPSEEK_API_KEY="${DEEPSEEK_API_KEY:-placeholder-unused}"
  export OPENCLAW_GATEWAY_TOKEN="${OPENCLAW_GATEWAY_TOKEN:-placeholder-unused}"
}

load_deepseek_key() {
  if [[ -n "${DEEPSEEK_API_KEY:-}" ]]; then
    if [[ "$DEEPSEEK_API_KEY" == *$'\n'* || "$DEEPSEEK_API_KEY" == *$'\r'* ]]; then
      echo "Error: DEEPSEEK_API_KEY environment value contains invalid newline characters." >&2
      exit 1
    fi
    export DEEPSEEK_API_KEY
    return 0
  fi

  local creds_file="$DSH_HOME/.credentials.yaml"
  if [[ ! -f "$creds_file" ]]; then
    echo "Error: credentials file not found at $creds_file (refs.DEEPSEEK_API_KEY required)." >&2
    exit 1
  fi

  local loaded_key
  loaded_key="$(python3 - "$creds_file" <<'PY'
import sys
from pathlib import Path
import yaml

creds_path = Path(sys.argv[1])
data = yaml.safe_load(creds_path.read_text(encoding="utf-8"))
if not isinstance(data, dict):
    raise SystemExit("Error: credentials YAML root is not a mapping.")
refs = data.get("refs")
if not isinstance(refs, dict):
    raise SystemExit("Error: credentials YAML missing 'refs' mapping.")
val = refs.get("DEEPSEEK_API_KEY")
if not isinstance(val, str) or not val.strip():
    raise SystemExit("Error: refs.DEEPSEEK_API_KEY is missing or empty.")
cleaned = val.strip()
if "\n" in cleaned or "\r" in cleaned:
    raise SystemExit("Error: refs.DEEPSEEK_API_KEY contains invalid newline characters.")
sys.stdout.write(cleaned)
PY
)"
  if [[ -z "$loaded_key" ]]; then
    echo "Error: refs.DEEPSEEK_API_KEY resolved to an empty value." >&2
    exit 1
  fi
  export DEEPSEEK_API_KEY="$loaded_key"
}

ensure_gateway_token() {
  mkdir -p "$OPENCLAW_RUNTIME_DIR"
  chmod 700 "$OPENCLAW_RUNTIME_DIR"
  local token_file="$OPENCLAW_RUNTIME_DIR/.gateway-token"
  if [[ ! -s "$token_file" ]]; then
    local tmp_tok="$token_file.tmp.$$"
    (
      umask 077
      python3 -c 'import secrets; print(secrets.token_hex(32))' > "$tmp_tok"
      chmod 600 "$tmp_tok"
      mv "$tmp_tok" "$token_file"
    )
  fi
  chmod 600 "$token_file"
  local tok
  tok="$(tr -d '[:space:]' < "$token_file")"
  if [[ -z "$tok" ]]; then
    echo "Error: gateway token file $token_file is empty." >&2
    exit 1
  fi
  export OPENCLAW_GATEWAY_TOKEN="$tok"
}

bootstrap_runtime() {
  mkdir -p "$OPENCLAW_RUNTIME_DIR"
  chmod 700 "$OPENCLAW_RUNTIME_DIR"

  python3 "$REPO_ROOT/tools/openclaw/bootstrap.py" \
    --repo-root /workspace/stochology \
    --openclaw-dir "$OPENCLAW_RUNTIME_DIR" \
    --no-detect-node >/dev/null

  python3 - "$OPENCLAW_RUNTIME_DIR" "$OPENCLAW_PORT" <<'PY'
import json
import os
import sys
import tempfile
from pathlib import Path

runtime_dir = Path(sys.argv[1]).resolve()
port = int(sys.argv[2])
cfg_path = runtime_dir / "openclaw.json"
container_home_dir = "/openclaw-home/.openclaw"

cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

# Rewrite any host-side OPENCLAW_DIR prefix produced by bootstrap.py into container path.
host_prefixes = {
    str(runtime_dir),
    str(Path(sys.argv[1]).expanduser()),
}

def rewrite_paths(obj):
    if isinstance(obj, str):
        for prefix in host_prefixes:
            if obj == prefix:
                return container_home_dir
            if obj.startswith(prefix + "/"):
                return container_home_dir + obj[len(prefix):]
        return obj
    if isinstance(obj, list):
        return [rewrite_paths(v) for v in obj]
    if isinstance(obj, dict):
        return {k: rewrite_paths(v) for k, v in obj.items()}
    return obj

cfg = rewrite_paths(cfg)

# Gateway loopback-facing config (Docker publishes strictly on 127.0.0.1:${OPENCLAW_PORT}).
gateway = cfg.setdefault("gateway", {})
gateway["mode"] = "local"
gateway["bind"] = "lan"
gateway["auth"] = {
    "mode": "token",
    "token": "${OPENCLAW_GATEWAY_TOKEN}",
}
gateway["controlUi"] = {
    "enabled": True,
    "allowedOrigins": [
        f"http://127.0.0.1:{port}",
        f"http://localhost:{port}",
    ],
}

# DeepSeek provider using current OpenClaw 2026.12.8 model IDs (no retired chat/reasoner IDs).
models = cfg.setdefault("models", {})
models["mode"] = "merge"
providers = models.setdefault("providers", {})
# Drop host-only provider cap overrides (no credentials inside container).
providers.pop("google", None)
providers.pop("xai", None)
providers["deepseek"] = {
    "baseUrl": "https://api.deepseek.com/v1",
    "api": "openai-completions",
    "apiKey": "${DEEPSEEK_API_KEY}",
    "models": [
        {
            "id": "deepseek-flash",
            "name": "DeepSeek V4.1 Flash",
            "api": "openai-completions",
            "reasoning": True,
            "input": ["text", "image"],
            "contextWindow": 1000000,
            "maxTokens": 65536,
        },
        {
            "id": "deepseek-v4-pro",
            "name": "DeepSeek V4 Pro",
            "api": "openai-completions",
            "reasoning": True,
            "input": ["text"],
            "contextWindow": 1000000,
            "maxTokens": 65536,
        },
    ],
}

# Hybrid routing (A2): flash default/translator, v4-pro for auditor/coordinator/editor.
flash_ref = "deepseek/deepseek-flash"
pro_ref = "deepseek/deepseek-v4-pro"

agents = cfg.setdefault("agents", {})
defaults = agents.setdefault("defaults", {})
defaults["model"] = {
    "primary": flash_ref,
    "fallbacks": [pro_ref],
}
defaults["decisionModel"] = flash_ref
defaults["utilityModel"] = flash_ref
compaction = defaults.get("compaction") if isinstance(defaults.get("compaction"), dict) else {}
compaction["model"] = flash_ref
defaults["compaction"] = compaction
# Drop host-only provider param entries (openrouter/openai) inside container.
defaults.pop("models", None)

entries = agents.setdefault("entries", {})
flash_agents = {"edition-translator", "system-1", "ci-custody"}
pro_agents = {"ai-pattern-auditor", "main", "manuscript-editor"}
for aid, entry in entries.items():
    if not isinstance(entry, dict):
        continue
    if aid in pro_agents:
        entry["model"] = {"primary": pro_ref, "fallbacks": [flash_ref]}
        entry["thinkingDefault"] = "medium"
    elif aid == "edition-translator":
        entry["model"] = {"primary": flash_ref, "fallbacks": [pro_ref]}
        entry["thinkingDefault"] = "low"
    elif aid in flash_agents:
        entry["model"] = {"primary": flash_ref, "fallbacks": [pro_ref]}
        entry.setdefault("thinkingDefault", "low")
    else:
        # Avoid dangling unavailable host providers (google/openai/xai/openrouter) in container.
        entry["model"] = {"primary": pro_ref, "fallbacks": [flash_ref]}

# Disable host-only or unavailable plugins so container boot stays clean and fast.
# Keep plugins.allow unset; remove non-bundled plugin entries that fail schema/load in container.
plugins = cfg.setdefault("plugins", {})
plugins.pop("allow", None)
p_entries = plugins.setdefault("entries", {})
remove_plugins = {
    "duckduckgo",
    "onnx",
    "parallel",
    "skill-workshop",
    "stochology-harness",
    "stochology-membrane",
    "tokenjuice",
}
disable_plugins = {
    "active-memory",
    "knowledge",
    "memory-core",
    "memory-wiki",
    "google",
    "openai",
    "xai",
}
for pid in remove_plugins:
    p_entries.pop(pid, None)
for pid in disable_plugins:
    p_entries[pid] = {"enabled": False}

fd, tmp_name = tempfile.mkstemp(prefix=".openclaw.json.", dir=str(runtime_dir))
tmp_path = Path(tmp_name)
try:
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(cfg, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.chmod(tmp_path, 0o600)
    os.replace(tmp_path, cfg_path)
finally:
    if tmp_path.exists():
        tmp_path.unlink(missing_ok=True)
PY
}

compose_cmd() {
  docker compose -f "$COMPOSE_FILE" --project-name "$PROJECT_NAME" "$@"
}

wait_for_health() {
  local url="http://127.0.0.1:${OPENCLAW_PORT}/healthz"
  local attempts="${1:-90}"
  local i
  for ((i = 1; i <= attempts; i++)); do
    if curl -sf --noproxy '*' "$url" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  echo "Error: OpenClaw gateway ($url) did not become healthy within ${attempts}s." >&2
  return 1
}

cmd_up() {
  require_compose
  load_deepseek_key
  ensure_gateway_token
  export_base_env
  bootstrap_runtime
  compose_cmd up -d
  wait_for_health 90
  echo "OpenClaw gateway is up on http://127.0.0.1:${OPENCLAW_PORT}/ (runtime: ${OPENCLAW_RUNTIME_DIR})."
}

cmd_down() {
  require_compose
  export_placeholder_env
  compose_cmd down
  echo "Stopped OpenClaw container. Runtime preserved in $OPENCLAW_RUNTIME_DIR."
}

cmd_status() {
  if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
    export_placeholder_env
    compose_cmd ps
  else
    echo "Docker daemon or Compose plugin is not reachable."
  fi
  echo ""
  echo "OPENCLAW_RUNTIME_DIR : $OPENCLAW_RUNTIME_DIR"
  echo "OPENCLAW_PORT        : 127.0.0.1:$OPENCLAW_PORT"
  echo "openclaw.json        : $([[ -f "$OPENCLAW_RUNTIME_DIR/openclaw.json" ]] && echo 'present' || echo 'absent')"
  if curl -sf --noproxy '*' "http://127.0.0.1:${OPENCLAW_PORT}/healthz" >/dev/null 2>&1; then
    echo "healthz              : ok"
  else
    echo "healthz              : unreachable"
  fi
}

cmd_logs() {
  require_compose
  export_placeholder_env
  local tail_lines="${1:-100}"
  if [[ ! "$tail_lines" =~ ^[1-9][0-9]*$ ]]; then
    echo "Error: invalid tail line count '$tail_lines' (expected positive integer)." >&2
    exit 1
  fi
  compose_cmd logs --tail="$tail_lines" openclaw-gateway
}

cmd_agent() {
  if [[ $# -lt 3 || $# -gt 4 ]]; then
    echo "Usage: tools/stack/openclaw_compose.sh agent <agent_id> <model> <prompt_file> [session_id]" >&2
    exit 1
  fi
  local agent_id="$1"
  local model="$2"
  local prompt_file="$3"
  local session_id="${4:-}"

  if [[ -z "$agent_id" || "$agent_id" == -* ]]; then
    echo "Error: invalid agent_id '$agent_id' (must be non-empty and not start with '-')." >&2
    exit 1
  fi
  if [[ -z "$model" || "$model" == -* ]]; then
    echo "Error: invalid model '$model' (must be non-empty and not start with '-')." >&2
    exit 1
  fi
  if [[ -n "$session_id" && "$session_id" == -* ]]; then
    echo "Error: invalid session_id '$session_id' (must not start with '-')." >&2
    exit 1
  fi
  if [[ ! -f "$prompt_file" ]]; then
    echo "Error: prompt file not found: $prompt_file" >&2
    exit 1
  fi

  require_compose
  if ! container_running "$CONTAINER_NAME"; then
    echo "Error: container '$CONTAINER_NAME' is not running. Run 'tools/stack/openclaw_compose.sh up' first." >&2
    exit 1
  fi
  # Host env vars are used only for Compose YAML interpolation; the running container holds real secrets.
  export_placeholder_env

  local args=(
    exec -T openclaw-gateway
    node /app/openclaw.mjs agent
    --agent "$agent_id"
    --model "$model"
    --message-file -
    --json
  )
  if [[ -n "$session_id" ]]; then
    args+=(--session-id "$session_id")
  fi
  compose_cmd "${args[@]}" < "$prompt_file"
}

run_smoke_probe() {
  local agent_id="$1"
  local model="$2"
  local thinking="$3"
  local expected="$4"
  local session_id="smoke-${agent_id}-$(date +%s)-$$"
  local tmp_base="${TMPDIR:-${XDG_CACHE_HOME:-$HOME/.cache}/stoch-tmp}"
  mkdir -p "$tmp_base"
  local tmp_out
  tmp_out="$(mktemp "$tmp_base/stoch-oc-smoke.XXXXXX.json")"
  trap "rm -f $(printf '%q' "$tmp_out"); trap - RETURN" RETURN
  printf 'Reply with exact token: %s\n' "$expected" | \
    compose_cmd exec -T openclaw-gateway \
      node /app/openclaw.mjs agent \
      --agent "$agent_id" \
      --model "$model" \
      --thinking "$thinking" \
      --session-id "$session_id" \
      --timeout 60 \
      --message-file - \
      --json > "$tmp_out"
  python3 - "$agent_id" "$model" "$expected" "$tmp_out" <<'PY'
import json
import os
import sys
from pathlib import Path

agent_id, model, expected, out_path = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
raw = Path(out_path).read_text(encoding="utf-8")
secrets = [v for v in (os.environ.get("DEEPSEEK_API_KEY", ""), os.environ.get("OPENCLAW_GATEWAY_TOKEN", "")) if v]

def extract_text(obj):
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        for key in ("text", "reply", "content", "output_text", "message"):
            val = obj.get(key)
            if isinstance(val, str) and val.strip():
                return val
        for key in ("payloads", "result", "response", "data", "messages"):
            val = obj.get(key)
            if val is not None:
                found = extract_text(val)
                if found:
                    return found
        for val in obj.values():
            found = extract_text(val)
            if found:
                return found
    if isinstance(obj, list):
        parts = []
        for item in obj:
            found = extract_text(item)
            if found:
                parts.append(found)
        if parts:
            return "\n".join(parts)
    return ""

try:
    payload = json.loads(raw)
except json.JSONDecodeError as exc:
    raise SystemExit(f"SMOKE FAIL {agent_id} ({model}): invalid JSON output ({exc})")

for secret in secrets:
    if secret in raw:
        raise SystemExit(f"SMOKE FAIL {agent_id} ({model}): secret leakage detected in output!")

text = extract_text(payload).strip()
if not text:
    raise SystemExit(f"SMOKE FAIL {agent_id} ({model}): empty reply text")
if expected not in text:
    print(f"SMOKE WARN {agent_id} ({model}): non-empty reply received without exact token {expected}")
else:
    print(f"SMOKE PASS {agent_id} ({model}): {expected}")
PY
}

cmd_smoke() {
  require_compose
  if ! container_running "$CONTAINER_NAME"; then
    echo "Error: container '$CONTAINER_NAME' is not running. Run 'tools/stack/openclaw_compose.sh up' first." >&2
    exit 1
  fi
  load_deepseek_key
  ensure_gateway_token
  export_base_env

  run_smoke_probe "edition-translator" "$FLASH_MODEL" "low" "OK-FLASH"
  run_smoke_probe "ai-pattern-auditor" "$PRO_MODEL" "medium" "OK-PRO"
}

cmd_translate_file() {
  if [[ $# -ne 2 ]]; then
    echo "Usage: tools/stack/openclaw_compose.sh translate-file <lang> <rel_path>" >&2
    exit 1
  fi
  local lang="$1"
  local rel_path="$2"

  case "$lang" in
    pt-BR|es|zh-CN|hi|ru|ar|af|fr|it|de|ja) ;;
    *)
      echo "Error: unsupported language '$lang'." >&2
      exit 1
      ;;
  esac
  if [[ -z "$rel_path" || "$rel_path" == /* || "$rel_path" == -* ]]; then
    echo "Error: unsafe relative path '$rel_path'." >&2
    exit 1
  fi
  python3 - "$REPO_ROOT/book-src" "$rel_path" <<'PY'
import sys
from pathlib import Path, PurePosixPath

book_src = Path(sys.argv[1]).resolve()
rel = sys.argv[2]
parts = PurePosixPath(rel).parts
if not parts or ".." in parts or "\\" in rel:
    raise SystemExit(f"Error: unsafe relative path '{rel}'.")
candidate = (book_src / rel).resolve()
try:
    candidate.relative_to(book_src)
except ValueError:
    raise SystemExit(f"Error: path escapes book-src/: '{rel}'.")
if not candidate.is_file():
    raise SystemExit(f"Error: source file not found: {book_src / rel}")
PY

  local tmp_base="${TMPDIR:-${XDG_CACHE_HOME:-$HOME/.cache}/stoch-tmp}"
  mkdir -p "$tmp_base"
  local tmp_prompt
  tmp_prompt="$(mktemp "$tmp_base/stoch-oc-translate.XXXXXX.md")"
  trap "rm -f $(printf '%q' "$tmp_prompt"); trap - RETURN" RETURN
  cat > "$tmp_prompt" <<EOF
Translate /workspace/stochology/book-src/${rel_path} losslessly into /workspace/stochology/target/translation-work/${lang}/${rel_path}.

Follow your AGENTS.md contract strictly:
- Use /workspace/stochology/translations/glossaries/${lang}.json and /workspace/stochology/.github/checks/publishing.toml.
- Keep Stochology version 1.0, exact source structure (for numbered chapters 01-64 only: Two-Layer ## Formal Note + ## Bridge, zero ## By the end of this chapter you can or ## Exercises; prologue 00, epilogue 65, framing pages, and appendices carry no ## Bridge spine), zero > Quotient blockquotes in 00-65, zero running-prose em-dashes, verbatim MathJax/citations/links/SVG attributes, and strict ${lang} locale hygiene (for pt-BR: zero pt-PT tokens).
- Never modify book-src/, crates/, formal/, .agents/, or tools/.
- Validate with: python3 /workspace/stochology/tools/pack_edition.py --validate-file ${lang} ${rel_path}
- Report: VERDICT | LANG | FILES | VALIDATE_FILE | FINDINGS
EOF
  local session_id="translate-${lang}-$(date +%s)-$$"
  cmd_agent "edition-translator" "$FLASH_MODEL" "$tmp_prompt" "$session_id"
}

cmd_lint() {
  validate_port
  bash -n "$0"
  python3 - "$COMPOSE_FILE" <<'PY'
import re
import sys
from pathlib import Path
import yaml

compose_path = Path(sys.argv[1])
raw = compose_path.read_text(encoding="utf-8")
if re.search(r"sk-[A-Za-z0-9_-]{16,}", raw):
    raise SystemExit(f"Hardcoded API key pattern detected in {compose_path}")
data = yaml.safe_load(raw)
if not isinstance(data, dict):
    raise SystemExit(f"Invalid YAML root in {compose_path}")
services = data.get("services")
if not isinstance(services, dict) or "openclaw-gateway" not in services:
    raise SystemExit("compose.openclaw.yaml must define service 'openclaw-gateway'")
svc = services["openclaw-gateway"]
if svc.get("restart") != "no":
    raise SystemExit("openclaw-gateway must use restart: 'no'")
if not svc.get("mem_limit"):
    raise SystemExit("openclaw-gateway must declare mem_limit")
ports = svc.get("ports") or []
if not ports:
    raise SystemExit("openclaw-gateway must publish loopback port 127.0.0.1")
for port_spec in ports:
    if not str(port_spec).startswith("127.0.0.1:"):
        raise SystemExit(f"Port {port_spec!r} must bind strictly to 127.0.0.1")
print(f"Validated {compose_path.name} safety invariants.")
PY
  if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
    HOST_UID="$HOST_UID" \
    HOST_GID="$HOST_GID" \
    REPO_ROOT="$REPO_ROOT" \
    OPENCLAW_RUNTIME_DIR="$OPENCLAW_RUNTIME_DIR" \
    OPENCLAW_PORT="$OPENCLAW_PORT" \
    OPENCLAW_IMAGE="$OPENCLAW_IMAGE" \
    DEEPSEEK_API_KEY="dummy-lint-only" \
    OPENCLAW_GATEWAY_TOKEN="dummy-lint-only" \
      docker compose -f "$COMPOSE_FILE" --project-name "$PROJECT_NAME" config -q
    echo "Docker Compose config validation passed."
  else
    echo "Note: 'docker compose' plugin not installed; skipped 'docker compose config -q'."
  fi
  echo "OpenClaw Compose lint passed."
}

cmd="${1:-help}"
if [[ $# -gt 0 ]]; then
  shift
fi

case "$cmd" in
  up) cmd_up "$@" ;;
  down) cmd_down "$@" ;;
  status) cmd_status "$@" ;;
  logs) cmd_logs "$@" ;;
  smoke) cmd_smoke "$@" ;;
  agent) cmd_agent "$@" ;;
  translate-file) cmd_translate_file "$@" ;;
  lint) cmd_lint "$@" ;;
  help|-h|--help) usage ;;
  *)
    echo "Error: unknown command '$cmd'." >&2
    usage >&2
    exit 1
    ;;
esac
