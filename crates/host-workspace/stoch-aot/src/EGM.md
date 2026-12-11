# stoch-aot/src

## Overview

Deterministic offline Wasmtime AOT precompiler binary (`stoch_aot_repro`) for `crates/host-workspace/stoch-aot`. It reads a compiled WebAssembly module (`.wasm`), precompiles it with Wasmtime Cranelift (`parallel_compilation(false)`) into a `.cwasm` artifact, and prints SHA-256 and BLAKE3 digests alongside byte lengths for both input and output artifacts.

## Interface

- `[Cargo.toml:stoch-aot]` Package manifest (`publish = false`) defining the `[Cargo.toml:stoch_aot_repro]` binary target mapped to `src/main.rs`.
- `[main.rs:main]` Binary entry point invoking `run()` and exiting with status code `1` on error.
- `[main.rs:--wasm]` Required CLI flag specifying the input `.wasm` file path.
- `[main.rs:--out]` Required CLI flag specifying the output `.cwasm` file path.
- `[main.rs:--target]` Optional CLI flag specifying the Wasmtime target triple (defaults to `"native"` label when omitted).
- `[main.rs:run]` Parses CLI arguments (`--wasm`, `--out`, optional `--target`), precompiles the module, writes `.cwasm` output, and prints a single-line report (`target=<label> wasm_bytes=<len> wasm_sha256=<hex> wasm_blake3=<hex> cwasm_bytes=<len> cwasm_sha256=<hex> cwasm_blake3=<hex>`).

## Invariants

- `[main.rs:#![deny(unsafe_code)]]` Denies unsafe code across the crate.
- `[main.rs:#![deny(missing_docs)]]` Denies missing documentation on public items.
- `[main.rs:#![deny(clippy::float_arithmetic)]]` Denies floating-point arithmetic.
- `[main.rs:#![forbid(clippy::cast_possible_truncation)]]` Forbids potentially truncating integer casts.
- `[main.rs:run]` Requires both `--wasm` and `--out` flags and rejects any unknown CLI flag.
- `[main.rs:next_arg]` Requires a following value argument for every parsed CLI flag (`--wasm`, `--out`, `--target`).
- `[main.rs:run]` Enforces `config.parallel_compilation(false)` on `wasmtime::Config` before constructing `Engine::new` and calling `precompile_module`.
- `[main.rs:sha256_hex]` Preallocates a 64-byte string and formats each SHA-256 digest byte as 2-digit lowercase hex (`{byte:02x}`).

## Side Effects

- `[main.rs:run]` Reads process CLI arguments via `std::env::args()`.
- `[main.rs:run]` Reads input `.wasm` bytes from disk via `std::fs::read(&wasm_path)`.
- `[main.rs:run]` Creates non-empty parent directories via `std::fs::create_dir_all(parent)`.
- `[main.rs:run]` Writes precompiled `.cwasm` bytes to disk via `std::fs::write(&out_path, &cwasm_bytes)`.
- `[main.rs:run]` Writes the digest and byte-length report line to stdout via `println!`.
- `[main.rs:main]` Writes error diagnostics to stderr via `eprintln!` and terminates with exit code `1` via `std::process::exit(1)`.

## Verification

- Build prerequisite (from repo root): `cargo build --release --offline --locked -p stoch-abi --target wasm32-unknown-unknown`
- Run (so `crates/host-workspace/.cargo/config.toml` loads): `cd crates/host-workspace && cargo test --offline --locked -p stoch-aot`
