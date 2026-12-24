---
trigger: always_on
---

# Resource-Safe Testing & Build Execution (`AMD Ryzen 7 7735HS + ZFS Host`)

1. **Always bound heavy test and build workloads:** Wrap `cargo test`, `cargo clippy`, `mdbook build`, `lean`, and Python platform/verification runs with `./tools/run_tests_safe.sh` (`rust`, `clippy`, `python`, `all`, or `./tools/run_tests_safe.sh -- <command...>`), which enforces a kernel cgroup v2 CPU/RAM/swap/IO cap, `nice -n 15 ionice -c 3`, capped parallelism (`STOCH_JOBS=4`, `STOCH_TEST_THREADS=4`), and automatic `TMPDIR` cleanup.
2. **Never write heavy artifacts or test databases to `/tmp` (`tmpfs`):** `/tmp` lives in RAM/swap (`tmpfs`) and triggers desktop/ZFS-zvol freezes when filled. Never set `CARGO_TARGET_DIR=/tmp/...` or store persistent/bulk test fixtures under `/tmp`; use short disk-backed `$XDG_CACHE_HOME/stoch-tmp/` (set automatically by `run_tests_safe.sh` and cleaned on exit, keeping Unix domain socket paths under Linux's 108-byte `SUN_LEN` limit).
3. **Never create duplicate `crates/host-workspace/target`:** Always invoke host-workspace Cargo commands from `crates/host-workspace` (so `crates/host-workspace/.cargo/config.toml` routes outputs to `target/host-workspace`) or explicitly set `CARGO_TARGET_DIR="$PWD/target/host-workspace"`.
4. **Clean up temporary directories deterministically:** Any Rust or Python test writing temporary `redb`/fixture directories MUST use RAII `Drop` guards or `tempfile.TemporaryDirectory` so aborted or passing runs leave zero leftover directories.
