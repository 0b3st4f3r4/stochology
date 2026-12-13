# Review Report -- Anti-Pseudoscience Governance Locks, External Tier-E Science Protocol, and Demarcation Gates

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-13 20:02 UTC`
- **Target File(s):** `tools/science-protocol/EGM.md`, `tools/science-protocol/PROTOCOL.toml`, `tools/science-protocol/README.md`, `tools/science-protocol/adapters.py`, `tools/science-protocol/run_pilot.py`, `tools/science-protocol/test_protocol.py`, `book-src/41-the-triad-and-the-minimum.md`, `book-src/50-methodological-families-reflexivity.md`
- **Leontief Verdict:** `CLEAN`

## Audited Central Thesis

Across branches `swarm-protocol-builder-1e6a3ee8` (`93b7fff7821636c6df57c4188f3f6e5b6df77a9a`) and `swarm-prose-patcher-fafb1566` (`3aa9281ff1e3753fc59138e8b62b71b95d386e66`), the external Tier-E pre-registration protocol (`tools/science-protocol/`) and governance clauses in Chapters `41` and `50` eliminate `Regime II` laundering of `VUS`/`Both`/out-of-AD/unconfirmed *in silico* records, close `Brake 4` anti-shielding and `F4` narrowing loopholes with finite non-extensible sunsets, keep `tools/science-protocol/` strictly outside `book-src/` (`AGENTS.md` §IV), and enforce non-commutative pre-seal manifests and Leiden bracket masking.

## Findings

No verified defects within this specialist's scope; none found.

## Verification & Counterexamples

- **External Tier-E Science Protocol Coverage (`93b7fff7`):**
  - `tools/science-protocol/PROTOCOL.toml:1`: verified frozen `v1.0.0` specification (`fixed_point_scale = 1_000_000`, `max_abs = 1_000_000_000`), bitemporal guard (`t_ev_utc <= t_disp_utc`), all 5 Tier-E cells (`scientific-literature`, `genomics`, `structural-biology`, `chemistry`, `mass-spectrometry`), disjoint holdouts (chromosome/gene/ancestry, Bemis-Murcko scaffold, `max(t_train) < min(t_test)`), deterministic permutation control (`seed = 20261213`), finite non-extensible `inconclusive_sunset_days` (`max_sunset_extensions = 0`) on `F1`-`F5`, and `max_narrowing_cycles = 1` on `F4`.
  - `tools/science-protocol/adapters.py:186`, `tools/science-protocol/adapters.py:363`, `tools/science-protocol/adapters.py:406`, `tools/science-protocol/adapters.py:463`, `tools/science-protocol/adapters.py:584`, `tools/science-protocol/adapters.py:691`, `tools/science-protocol/adapters.py:852`: verified `evaluate_layer0_gate` blocks `Regime II` across all adversarial triggers (`VUS`/`pi_i=1`, `ClinVar` conflict, `STRING tscore > 0 & escore == 0`, `s_max < tau_ad`, `extrapolated_beyond_train`, `plddt < 50`, `schymanski_level >= 3`, incompatible `--col-map`, `AlphaGenome` artifact, `library_spectra_truncated`, `relative_score_only`), `evaluate_without_olc` forbids `argmin`, `BoundedLinearChart` / `UnboundedRationalChart` use exact `Fraction` arithmetic preserving strict monotonicity and `phi_a < 1` on `[0, inf)`, `binding_set_within_fwer` matches `stoch-core` bits (`1/2/4`, `0` on step-0 absorption or missing active axis, skipping `Vital` on `absorbed`), `PreSealManifest` enforces canonical non-commutative step ordering and refuses silent defaults, and `mask_leiden_brackets` prevents restored-text leaks and marker collisions.
  - `tools/science-protocol/run_pilot.py:124`, `tools/science-protocol/run_pilot.py:204`, `tools/science-protocol/run_pilot.py:364`, `tools/science-protocol/run_pilot.py:551`: verified offline pilot mode and live mode, SHA-256 manifest sealing, deterministic permutation control, and strict refusal of `--out` inside `book-src/`.
  - `tools/science-protocol/test_protocol.py:38`, `tools/science-protocol/README.md:1`, `tools/science-protocol/EGM.md:1`: verified 18 unit tests and complete interface/invariant/side-effect documentation.
- **Governance Prose Coverage (`3aa9281f`):**
  - `book-src/41-the-triad-and-the-minimum.md:291`: verified `D_rev` exclusion of `VUS` (`pi_i = 1`), asymmetric `Both` conflicts, out-of-domain extrapolations, and unconfirmed *in silico* predictions from `Regime II` fractional probing.
  - `book-src/50-methodological-families-reflexivity.md:277`, `book-src/50-methodological-families-reflexivity.md:362`, `book-src/50-methodological-families-reflexivity.md:366`: verified `Brake 4` anti-shielding clause against exempting interventions from `F_1`-`F_5`, finite non-self-extending sunset on the inconclusive zone, and pre-registered integer cap `N_narrow,max >= 1` on `F_4` narrowing cycles.
- **Commands Executed (all exited `0`):**
  - `python3 -m unittest discover -s tools/science-protocol -v` -> exit `0` (`18` tests OK); `tools/science-protocol/run_pilot.py:551` offline pilot CLI execution -> exit `0` (`status: "PASS"`, `0` Regime II leaks, `book-src/` untouched).
  - `python3 .github/checks/structure.py`, `python3 .agents/scripts/check_notation.py`, `python3 .agents/scripts/check_symbolic_math.py` (`13/13 PASS`), and `python3 .agents/scripts/check_custody_provenance.py --diff-ref d1bb287ea --head-ref HEAD --strict-bloat --strict-trailers --allow-pending-on-non-main` -> exit `0`.

## Reviewer Independence Disclosure

This review was conducted independently in strictly read-only Review Mode by `rigor-verifier` on isolated worktree commits `93b7fff7821636c6df57c4188f3f6e5b6df77a9a` and `3aa9281ff1e3753fc59138e8b62b71b95d386e66` without modifying any manuscript, Rust, Lean, or protocol source files.
