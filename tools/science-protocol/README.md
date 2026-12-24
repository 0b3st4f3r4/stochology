# Stochology External Science Protocol (`tools/science-protocol`)

> **Boundary (`AGENTS.md` §IV):** This package is an **external empirical companion** strictly outside `book-src/`. No chapter or appendix in `book-src/` may cite files, symbols, or CLI outputs from `tools/science-protocol/`.

## Purpose

This pure Python 3.12 standard-library package couples Stochology's five pre-registered falsifiers (`F1`–`F5`), Collapse Propositions `1`–`3`, and the Ch. 100 `10 bits/s` cognitive-queue bound to the five Tier-E domain cells from `science-overview` (`scientific-literature`, `genomics`, `structural-biology`, `chemistry`, `mass-spectrometry`) while enforcing discrete anti-pseudoscience demarcation gates before any continuous cross-domain scaling occurs.

## Package Contents

- `PROTOCOL.toml` — Frozen `v1.0.0` empirical pre-registration specification: domain MCID and metrological floors (`ppm * 2e-4 Da`, `10^-d`, `Grpmax FAF`, `S_max`), finite non-extensible sunsets on the Inconclusive Zone (`F1`–`F5`), pre-registered narrowing-cycle cap on `F4`, disjoint holdouts (chromosome/gene/ancestry, Bemis–Murcko scaffold, strict temporal cutoff `max(t_train) < min(t_test)`), deterministic axis/label permutation negative controls, native baselines, and bitemporal snapshot rules (`t_ev <= t_disp`, SHA-256).
- `adapters.py` — Pure stdlib implementation of:
  - **Layer 0 (`evaluate_layer0_gate`):** Discrete anti-pseudoscience gates blocking `Regime II` (`a*_MMR > 0`) on `VUS` ($\pi_i = 1$), asymmetric `Both` conflicts (`ClinVar` conflicting, `STRING tscore > 0` with `escore = 0`), out-of-AD (`S_max < tau_AD`, `Extrapolated_Beyond_Train`), `IDP pLDDT < 50`, `Schymanski >= 3`, `--col-map` incompatibility (`IC50` vs `Ki`), and `AlphaGenome` high-quantile/low-raw artifacts.
  - **Layer 1 (`evaluate_without_olc`):** Unaggregated native domain ratios forbidding `argmin` election whenever Sen's OLC is not satisfied.
  - **Layer 2 (`BoundedLinearChart`, `UnboundedRationalChart`, `binding_set_within_fwer`):** Strictly increasing charts into `[0, 1]` using exact rational arithmetic (`phi(0) = 0`, `phi(tau_native) = tau_unit`, `phi < 1` on unbounded domains) and `AxisMask` bitmasks (`1=epi, 2=vital, 4=gov`, `0` on step-0 absorption or missing active score) aligned bit-for-bit with `stoch-core`.
  - **`PreSealManifest`:** Immutable dataclass enforcing canonical non-commutative preprocessing order, `raw_sha256`, strict rejection of silent speciation defaults (`adduct`, `charge`, `ms_level`), `before`/`after` counts, bivariate coverage (`coverage_count_ratio`, `coverage_intensity_ratio`), and `library_spectra_truncated`.
  - **`mask_leiden_brackets`:** Epigraphic wrapper converting `[abc]` to `?` / `#` markers and masking `(...)` / `<...>` before `predictingthepast` preprocessing.
- `run_pilot.py` — Executable CLI supporting `--mode dry-run` (sealed SHA-256 pre-registration manifest, Layer 0–2 cross-validation, deterministic fixed-seed negative permutation control, JSON stdout) and `--mode live` (Tier-E plugin hook inspection and optional read-only probe execution).
- `preregistration.py` — Public Pre-Registration Package CLI generating an immutable, byte-deterministic OSF/Zenodo-ready dossier (`PREREGISTRATION.md`, `prereg_manifest.json`, `SHA256SUMS.txt`) in `--out-dir` (default `target/preregistration/`, strictly refusing `book-src/`) covering Collapse Propositions 1–3 (`Blind Undersizing`, `Impotent Lucidity Before Ruin`, `Cynical Capture and Pillaging`), Five Canonical Falsifiers (`F1`–`F5`) with `E_trip = 20` / `alpha_test = 0.05`, non-extensible sunsets, `F2` unilateral shock-exposure gate, `2000`-permutation negative control, and the Ch. 95 `10 bits/s` cognitive-queue and sequential fluency latency lower bounds.
- `test_protocol.py` — `unittest` suite covering Layer 0–2 invariants, CLI modes, Collapse Propositions 1–3, Ch. 100 `10 bits/s` bounds, deterministic bundle sealing, and `book-src/` write-refusal guards.

## Usage

```bash
ruff check tools/science-protocol/
python3 -m unittest discover -s tools/science-protocol -v
python3 tools/science-protocol/run_pilot.py --mode dry-run
python3 tools/science-protocol/run_pilot.py --mode live
python3 tools/science-protocol/preregistration.py --out-dir target/preregistration
```
