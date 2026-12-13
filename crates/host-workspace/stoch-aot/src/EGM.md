# stoch-aot/src

## Overview

Deterministic offline Wasmtime AOT precompiler binary (`stoch_aot_repro`) for `crates/host-workspace/stoch-aot`. It reads a compiled WebAssembly module (`.wasm`), precompiles it with Wasmtime Cranelift (`Config::new()`, `default-features = false` with `cranelift` and `all-arch`) into a `.cwasm` artifact, and prints SHA-256 and BLAKE3 digests alongside byte lengths for both input and output artifacts.

## Interface

- `[../Cargo.toml:stoch_aot_repro]` Binary target `stoch_aot_repro` (`path = "src/main.rs"`, `publish = false`) with dependencies `blake3`, `sha2`, and `wasmtime` (`default-features = false`, `features = ["cranelift", "all-arch"]`).
- `[main.rs:main]` Binary entry point invoking `run()` and exiting with status code `1` on error.
- `[main.rs:--wasm]` Required CLI flag specifying the input `.wasm` file path (`run`).
- `[main.rs:--out]` Required CLI flag specifying the output `.cwasm` file path (`run`).
- `[main.rs:--target]` Optional CLI flag specifying the Wasmtime target triple passed to `wasmtime::Config::target` (defaults to `"native"` label when omitted) (`run`).
- `[main.rs:run]` Parses CLI arguments (`--wasm`, `--out`, optional `--target`), precompiles the module via `Engine::precompile_module`, writes `.cwasm` output, and prints a single-line report (`target=<label> wasm_bytes=<len> wasm_sha256=<hex> wasm_blake3=<hex> cwasm_bytes=<len> cwasm_sha256=<hex> cwasm_blake3=<hex>`).
- `[main.rs:next_arg]` Consumes the value argument following a parsed CLI flag.
- `[main.rs:sha256_hex]` Computes the lowercase hexadecimal SHA-256 digest of a byte slice.

## Invariants

- `[main.rs:#![deny(unsafe_code)]]` Denies unsafe code across the crate.
- `[main.rs:#![deny(missing_docs)]]` Denies missing documentation on public items.
- `[main.rs:#![deny(clippy::float_arithmetic)]]` Denies floating-point arithmetic.
- `[main.rs:#![forbid(clippy::cast_possible_truncation)]]` Forbids potentially truncating integer casts.
- `[main.rs:run]` Requires both `--wasm` and `--out` flags, rejects any unknown CLI flag, and validates `--target`, `Engine::new(&config)`, and `precompile_module` before creating parent directories or writing `--out`.
- `[main.rs:next_arg]` Requires a following value argument for every parsed CLI flag (`--wasm`, `--out`, `--target`).
- `[main.rs:sha256_hex]` Preallocates a 64-byte string and formats each SHA-256 digest byte as 2-digit lowercase hex (`{byte:02x}`).

## Side Effects

- `[main.rs:run]` Reads process CLI arguments via `std::env::args().skip(1)`.
- `[main.rs:run]` Reads input `.wasm` bytes from disk via `std::fs::read(&wasm_path)`.
- `[main.rs:run]` Creates non-empty parent directories via `std::fs::create_dir_all(parent)`.
- `[main.rs:run]` Writes precompiled `.cwasm` bytes to disk via `std::fs::write(&out_path, &cwasm_bytes)`.
- `[main.rs:run]` Writes the digest and byte-length report line to stdout via `println!`.
- `[main.rs:main]` Writes `stoch_aot_repro error: {msg}` to stderr via `eprintln!` and terminates with exit code `1` via `std::process::exit(1)` when `run()` returns `Err`.

## Verification

- Run: `cargo build --release --offline --locked -p stoch-abi --target wasm32-unknown-unknown && (cd crates/host-workspace && cargo test --offline --locked && cargo test --offline --locked -p stoch-host --features simulated-hsm-ffi && cargo test --doc --offline --locked -p stoch-host)`
