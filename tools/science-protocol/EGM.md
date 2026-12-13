# External Empirical Science Protocol (`tools/science-protocol`)

## Overview

Pure Python 3.12 standard-library empirical pre-registration specification (`PROTOCOL.toml`), domain anti-pseudoscience adapters (`adapters.py`), CLI pilot runner (`run_pilot.py`), and verification test suite (`test_protocol.py`) coupling Stochology's falsifiers `F1`–`F5` to the five `science-overview` Tier-E cells (`scientific-literature`, `genomics`, `structural-biology`, `chemistry`, `mass-spectrometry`) strictly outside `book-src/`.

## Interface

- Frozen specification (`PROTOCOL.toml`):
  - Protocol metadata (`[protocol]` `version = "1.0.0"`, `fixed_point_scale = 1_000_000`, `max_abs = 1_000_000_000`, `e_trip_coupling_rule = "E_trip = 1 / alpha_test"`), bitemporal rules (`[bitemporal_snapshot]`), Layer 2 chart defaults (`[layer2_charts]`), deterministic permutation controls (`[controls.negative_permutation]` with `n_permutations = 2000`), holdout invariants (`[holdout_protocols.*]`), Tier-E cell registries (`[tier_e_cells.*]` with per-cell `mcid_delta_min_calibration_note`), and falsifier parameters (`[falsifiers.F1]`–`[falsifiers.F5]` with `alpha_test` and `E_trip` anytime-valid coupling).
- Layer 0–2 adapters & wrappers (`adapters.py`):
  - Constants & enums: `SCALE`, `MAX_ABS`, `EPI_BIT`, `VITAL_BIT`, `GOV_BIT`, `CANONICAL_PREPROCESS_ORDER`, `GateRoute`, `AxisMask` (`[adapters.py:SCALE]`, `[adapters.py:CANONICAL_PREPROCESS_ORDER]`, `[adapters.py:GateRoute]`, `[adapters.py:AxisMask]`).
  - Bitemporal & Layer 0–1 functions: `ensure_bitemporal_order`, `Layer0Input`, `Layer0Decision`, `evaluate_layer0_gate`, `NoOlcReport`, `evaluate_without_olc` (`[adapters.py:ensure_bitemporal_order]`, `[adapters.py:evaluate_layer0_gate]`, `[adapters.py:evaluate_without_olc]`).
  - Layer 2 charts & FWER mask: `BoundedLinearChart`, `UnboundedRationalChart`, `binding_set_within_fwer` (`[adapters.py:BoundedLinearChart]`, `[adapters.py:UnboundedRationalChart]`, `[adapters.py:binding_set_within_fwer]`).
  - Pre-seal & epigraphy wrappers: `PreSealManifest`, `mask_leiden_brackets` (`[adapters.py:PreSealManifest]`, `[adapters.py:mask_leiden_brackets]`).
- Pilot CLI (`run_pilot.py`):
  - `EXPECTED_CELLS`, `EXPECTED_FALSIFIERS`, `LIVE_HOOK_SPECS`, `load_and_validate_protocol`, `run_layer_cross_validation`, `run_negative_permutation_control`, `inspect_live_hooks`, `build_parser`, `main` with `--mode {dry-run,live}`, `--protocol`, `--seed`, `--cells`, `--plugins-root`, `--execute-live`, and `--out` (`[run_pilot.py:load_and_validate_protocol]`, `[run_pilot.py:run_layer_cross_validation]`, `[run_pilot.py:run_negative_permutation_control]`, `[run_pilot.py:main]`).
- Unit tests (`test_protocol.py`):
  - `ChartMonotonicityTests`, `AxisMaskAndFwerTests`, `Layer0AndLayer1Tests`, `PreSealManifestTests`, `LeidenMaskingTests`, `DryRunAndLiveCliTests` (`[test_protocol.py:ChartMonotonicityTests]`, `[test_protocol.py:AxisMaskAndFwerTests]`, `[test_protocol.py:PreSealManifestTests]`).

## Invariants

- `evaluate_layer0_gate` forbids `Regime II` (`regime_ii_allowed == False`) on every adversarial failure (`tampering`, `unverified_attestation`, `preseal_valid == False`, `paraconsistent_both`, `clinvar_conflicting`, `string_tscore > 0` with `string_escore == 0`, `is_vus` / `pi_i == 1`, `s_max < tau_ad`, `extrapolated_beyond_train`, `plddt < 50`, `schymanski_level >= 3`, incompatible `--col-map`, `alphagenome_quantile > tau_q` with `|raw_score| < delta_raw_min`, `library_spectra_truncated`, `relative_score_only`, `d_rev_satisfied == False`), routing strictly to `Regime III-B`, `Quarantine (Regime III-A)`, `UnilateralProbeRefusal`, or `StandpointEscalation` (`[adapters.py:evaluate_layer0_gate]`).
- `evaluate_without_olc` always returns `olc_satisfied == False`, `argmin_forbidden == True`, `binding_axis is None`, and `binding_mask == 0` (`[adapters.py:evaluate_without_olc]`).
- `BoundedLinearChart` and `UnboundedRationalChart` compute in exact `fractions.Fraction` arithmetic, enforce `phi(0) == 0`, `phi(tau_native) == tau_unit`, strict monotonicity, bounded domain `[0, s_max]` (`phi(s_max) == 1`), and strict `phi(s) < 1` on `[0, inf)` (`[adapters.py:BoundedLinearChart]`, `[adapters.py:UnboundedRationalChart]`).
- `binding_set_within_fwer` rejects `float` and `bool` inputs, matches `stoch-core` bit assignments (`1 = epi`, `2 = vital`, `4 = gov`, `0 = none`), returns `0` on step-0 absorption (`absorbed=True, step=0`) or any missing active axis, and skips `Vital` when `absorbed=True, step >= 1` (`[adapters.py:binding_set_within_fwer]`).
- `PreSealManifest` is frozen/immutable, enforces strictly increasing indices along `CANONICAL_PREPROCESS_ORDER` starting with `"speciation_explicit"`, rejects silent speciation defaults (`adduct`, `charge`, `ms_level`, unreduced `[2M...]` dimers), validates `peaks_after <= peaks_before`, `spectra_after <= spectra_before`, coverage ratios in `[0, 1]`, explicit `library_spectra_truncated`, and `t_ev_utc <= t_disp_utc` (`[adapters.py:PreSealManifest]`).
- `mask_leiden_brackets` removes all `[]()<>` and `〚〛` delimiters, masks `[abc]` to length-preserving `?` or unknown-length `#`, masks/drops `(...)` and `<...>` editorial spans, rejects unbalanced brackets, and prevents `##`, `?#`, and `#?` collisions (`[adapters.py:mask_leiden_brackets]`).
- `run_pilot.py` requires `PROTOCOL.toml` `version == "1.0.0"`, `t_ev_utc <= t_disp_utc`, non-empty per-cell `mcid_delta_min_calibration_note`, `E_trip * alpha_test == 1` anytime-valid coupling for `F1`–`F5`, finite `inconclusive_sunset_days > 0` with `max_sunset_extensions == 0` for `F1`–`F5`, finite `F4.max_narrowing_cycles` in `1..2`, disjoint holdout invariants, and refuses `--out` paths inside `book-src/` (`[run_pilot.py:load_and_validate_protocol]`, `[run_pilot.py:main]`).

## Side Effects

- `run_pilot.py --mode dry-run` reads `PROTOCOL.toml` and prints a JSON report to stdout with zero filesystem writes unless `--out` is explicitly specified outside `book-src/` (`[run_pilot.py:main]`).
- `run_pilot.py --mode live` inspects installed plugin skill directories under `--plugins-root` (default `~/.gemini/config/plugins`); when `--execute-live` is passed, it executes a read-only `predictingthepast/scripts/preprocess.py` subprocess probe with Leiden-masked input (`[run_pilot.py:inspect_live_hooks]`).
- `test_protocol.py` spawns `run_pilot.py` subprocesses to verify `--mode dry-run`, `--mode live`, and the `book-src/` write guard (`[test_protocol.py:DryRunAndLiveCliTests]`).

## Verification

- Run: `ruff check tools/science-protocol/`
- Run: `python3 -m unittest discover -s tools/science-protocol -v`
- Run: `python3 tools/science-protocol/run_pilot.py --mode dry-run`
