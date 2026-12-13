# Python ABI v1 Reference Consumer (`consumers/python`)

**This consumer is a test double built to rehearse the ABI; the trigger of PLAN §4.2 remains unmet.**

Standalone, zero-external-dependency Python 3.12+ reference consumer driving the native `cdylib` (`target/release/libstoch_abi.so`) of `crates/stoch-abi` using only the Python standard library (`ctypes`, `struct`, `hashlib`, `tomllib`, `dataclasses`, `unittest`).

## Files

| File | Purpose |
| :--- | :--- |
| `adapter.py` | Parses `crates/stoch-abi/abi.toml`, builds/loads `libstoch_abi.so`, verifies `abi_version() == 1` and `vectors_hash`, implements exact little-endian wire codecs (`StateRec` 256B, `RegimeOut` 64B, `VerdictOut` 64B, `StepTriple` 40B, `DiagnosisOut` 56B), computes `AxisMask` / `binding_set_within`, and enforces strict ex-post separation (`DiagnosisView`). |
| `run.py` | Drives all `60` rows in `crates/stoch-core/vectors.kv` (`58` expressible + `2` declared inexpressible `a10`/`a11`, `0` diverging), plus `AxisMask`/`binding_set_within` parity and `DiagnosisView` ex-post separation checks. |
| `test_consumer.py` | `unittest` suite covering divergence points `D1`–`D14`, wire roundtrips, `ESC-03` extensions, `AxisMask`/`binding_set_within`, handshake/close checks, ex-post separation, and full 60-row fixture parity. |
| `mutation.py` | `14`-point divergence mutation harness (`D1`–`D14`) executing each targeted single-point mutation over temporary copies in `tempfile.TemporaryDirectory`. |

## Architecture Notes

- **31-bit native arena (`Arena`)**: `crates/stoch-abi`'s C exports accept `i32` addresses (`as usize as *const _`), so `adapter.py` allocates page-aligned anonymous RW memory in `(0, 0x8000_0000)` via `libc.mmap` (`MAP_32BIT`, falling back to `MAP_FIXED_NOREPLACE` probes) and exposes a `memoryview(...).cast("B")` rebuilt on growth (`reserve()` / `ensure()`).
- **Strict ex-post separation**: `DiagnosisView` is a `@dataclass(frozen=True, slots=True)` carrying no conversion method back to `StateRec`, and `Core.step()`, `Core.accept()`, and `encode_state_rec()` explicitly reject `DiagnosisView` with `AbiError("E_EX_POST_SEPARATION", ...)`.
- **Declared wire skips (`L2`/`L3`)**: Rows `a10` and `a11` in `crates/stoch-core/vectors.kv` declare axis counts that disagree with the 7-slot guard readings (`DECLARED_SKIPS = {"a10", "a11"}`) and are skipped with drift detection.

## Verification

```sh
cargo build --release --offline -p stoch-abi
python3 consumers/python/run.py
python3 -m unittest consumers/python/test_consumer.py
python3 consumers/python/mutation.py
ruff check consumers/python/
```
