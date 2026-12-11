# stoch-vectors

## Overview

Crate root for `stoch-vectors` (`rlib` + `stoch-vectors` binary), the normative fixture, coverage-corpus, topology-parity, and concordance verification harness built over `stoch-core`, `stoch-math`, and `fixture.toml`. Contains production source under `src/` and integration tests under `tests/` (excluded from source symbol extraction).

## Subdirectories & Boundaries

- `src`: [./src/EGM.md](./src/EGM.md) - Normative `.kv` parser/renderer, `stoch-core` fixture runner, 52-case coverage generator/census, 7-site/35-triple Vandermonde Table B.1 reconciliation engine, `AGENTS.md` concordance sweeper, `stoch-math` operator wrappers, and CLI entrypoint.
