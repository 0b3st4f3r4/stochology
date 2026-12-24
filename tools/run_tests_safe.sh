#!/usr/bin/env bash
set -euo pipefail

# Resource-bounded test/build runner for Stochology.
# Prevents desktop UI & ZFS swap freezes by running workloads inside a kernel cgroup v2
# memory/CPU/IO scope (systemd-run --user --scope) at low priority (nice 15, ionice idle),
# throttling Cargo/libtest parallelism, and pointing TMPDIR at disk-backed ${XDG_CACHE_HOME:-~/.cache}/st
# instead of tmpfs /tmp (short path keeps Unix domain socket tests under Linux's 108B SUN_LEN).

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

STOCH_JOBS="${STOCH_JOBS:-4}"
STOCH_TEST_THREADS="${STOCH_TEST_THREADS:-4}"
STOCH_CPU_QUOTA="${STOCH_CPU_QUOTA:-400%}"
STOCH_MEM_HIGH="${STOCH_MEM_HIGH:-6G}"
STOCH_MEM_MAX="${STOCH_MEM_MAX:-8G}"
STOCH_SWAP_MAX="${STOCH_SWAP_MAX:-1G}"
STOCH_IO_WEIGHT="${STOCH_IO_WEIGHT:-50}"

export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-$STOCH_JOBS}"
export RUST_TEST_THREADS="${RUST_TEST_THREADS:-$STOCH_TEST_THREADS}"
export RAYON_NUM_THREADS="${RAYON_NUM_THREADS:-$STOCH_JOBS}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}"
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-2}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-2}"

TMP_BASE="${XDG_CACHE_HOME:-$HOME/.cache}/st"
mkdir -p "$TMP_BASE"
RUN_TMPDIR="$(mktemp -d "${TMP_BASE}/r.XXXX")"
export TMPDIR="$RUN_TMPDIR"
export TEMP="$RUN_TMPDIR"
export TMP="$RUN_TMPDIR"

cleanup_tmpdir() {
  rm -rf "$RUN_TMPDIR"
}
trap cleanup_tmpdir EXIT INT TERM

run_bounded() {
  if command -v systemd-run >/dev/null 2>&1 && systemd-run --user --scope --quiet \
      -p "CPUQuota=${STOCH_CPU_QUOTA}" \
      -p "MemoryHigh=${STOCH_MEM_HIGH}" \
      -p "MemoryMax=${STOCH_MEM_MAX}" \
      -p "MemorySwapMax=${STOCH_SWAP_MAX}" \
      -p "IOWeight=${STOCH_IO_WEIGHT}" \
      true 2>/dev/null; then
    exec_prefix=(
      systemd-run --user --scope --quiet
      -p "CPUQuota=${STOCH_CPU_QUOTA}"
      -p "MemoryHigh=${STOCH_MEM_HIGH}"
      -p "MemoryMax=${STOCH_MEM_MAX}"
      -p "MemorySwapMax=${STOCH_SWAP_MAX}"
      -p "IOWeight=${STOCH_IO_WEIGHT}"
    )
    if command -v nice >/dev/null 2>&1 && command -v ionice >/dev/null 2>&1; then
      "${exec_prefix[@]}" nice -n 15 ionice -c 3 "$@"
    else
      "${exec_prefix[@]}" "$@"
    fi
  elif command -v nice >/dev/null 2>&1 && command -v ionice >/dev/null 2>&1; then
    nice -n 15 ionice -c 3 "$@"
  else
    "$@"
  fi
}

run_host_cargo() {
  local subcmd="$1"
  shift
  if [ -d "$REPO_ROOT/vendor-host" ]; then
    (cd "$REPO_ROOT/crates/host-workspace" && run_bounded cargo "$subcmd" "$@")
  else
    local host_rustflags='--cfg curve25519_dalek_backend="serial"'
    if [ -n "${RUSTFLAGS:-}" ]; then
      case " $RUSTFLAGS " in
        *'curve25519_dalek_backend='*) host_rustflags="$RUSTFLAGS" ;;
        *) host_rustflags="$RUSTFLAGS $host_rustflags" ;;
      esac
    fi
    (
      cd "$REPO_ROOT"
      CARGO_TARGET_DIR="$REPO_ROOT/target/host-workspace" \
        RUSTFLAGS="$host_rustflags" \
        run_bounded cargo "$subcmd" --manifest-path "$REPO_ROOT/crates/host-workspace/Cargo.toml" "$@"
    )
  fi
}

cmd_rust() {
  (cd "$REPO_ROOT" && run_bounded cargo test --workspace --offline --locked)
  run_host_cargo test --offline --locked
  run_host_cargo test --offline --locked -p stoch-host --features simulated-hsm-ffi
  run_host_cargo test --doc --offline --locked -p stoch-host
}

cmd_clippy() {
  (cd "$REPO_ROOT" && run_bounded cargo clippy --workspace --all-targets --offline --locked -- -D warnings)
  run_host_cargo clippy --all-targets --offline --locked -- -D warnings
}

cmd_python() {
  (
    cd "$REPO_ROOT"
    run_bounded python3 -m unittest discover -s tools -p 'test_*.py'
    run_bounded python3 -m unittest discover -s tools/science-protocol -p 'test_*.py'
    run_bounded cargo build --release --offline --locked -p stoch-abi
    run_bounded python3 -m unittest discover -s consumers/python -p 'test_*.py'
    run_bounded python3 consumers/python/run.py
    run_bounded python3 consumers/python/mutation.py
    run_bounded python3 .github/checks/structure.py
    run_bounded python3 .agents/scripts/check_egm_drift.py
  )
}

cmd_all() {
  cmd_rust
  cmd_clippy
  cmd_python
}

usage() {
  cat <<'EOF'
Usage:
  tools/run_tests_safe.sh [rust|clippy|python|all]
  tools/run_tests_safe.sh -- <command...>

Defaults to 'all' if no arguments are supplied.
Environment overrides:
  STOCH_JOBS=4  STOCH_TEST_THREADS=4  STOCH_CPU_QUOTA=400%
  STOCH_MEM_HIGH=6G  STOCH_MEM_MAX=8G  STOCH_SWAP_MAX=1G  STOCH_IO_WEIGHT=50
EOF
}

case "${1:-all}" in
  rust)
    cmd_rust
    ;;
  clippy)
    cmd_clippy
    ;;
  python)
    cmd_python
    ;;
  all)
    cmd_all
    ;;
  --help|-h|help)
    usage
    ;;
  --)
    shift
    if [ "$#" -eq 0 ]; then
      usage >&2
      exit 2
    fi
    run_bounded "$@"
    ;;
  *)
    run_bounded "$@"
    ;;
esac
