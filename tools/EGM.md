# Stochology Tooling, Packaging & Platform Suite (`tools`)

## Overview

Pure Python standard-library and platform tooling supporting corpus indexing (`_stoch_corpus.py`), web/PWA asset bundling (`build_web_assets.py`), environment diagnostics (`doctor.py`), Step-3 routing state-space verification (`verify_step3_routing.py`), translated Stochology edition validation and reproducible archive packaging (`pack_edition.py`), the external Tier-E empirical science protocol (`science-protocol/`), and downstream Lakehouse, Helm, and OpenClaw subsystems. `pack_edition.py` prepares `appendix-c-sources.md` while preserving verbatim bibliography entries, validates translated Markdown and SVG files losslessly against `book-src/` using configuration from `.github/checks/publishing.toml`, and packs verified editions into reproducible USTAR `.tar.xz` archives in `translations/editions/<lang>.tar.xz`. `build_web_assets.py` generates `atlas.json`, `provenance.json`, `companion.json` (`FALSIFIERS_CATALOG`, `REFUSALS_CATALOG`, `BRAKES_CATALOG`, and `S1`–`S7` working rooms resolved verbatim against `appendix-d-claim-ledger.md` and `appendix-c-sources.md`), and `offline-manifest.json`, while compacting theme CSS, optimizing plate images, and staging `stoch_abi.wasm`.

## Interface

- Subdirectories:
  - [`./helm/EGM.md`](./helm/EGM.md) — k3s/Helm deployment CLI (`deploy.sh`), OpenClaw config/portal reconciliation, SQLite-to-PostgreSQL blackboard mirroring, OpenClaw ops sync, Data Catalog builder, and `stochology-stack` chart + DuckDB Query Gateway.
  - [`./lakehouse/EGM.md`](./lakehouse/EGM.md) — Medallion Lakehouse builder (`build_lakehouse.py`), DuckDB/Parquet/PostgreSQL/pgvector ETL, `lakehouse.sh`, and `queries.sql`.
  - [`./lib/EGM.md`](./lib/EGM.md) — Shared POSIX/Bash Docker checks (`docker_common.sh`) and PostgreSQL `\copy` stream emitter (`postgres_load_stream.sh`).
  - [`./openclaw/EGM.md`](./openclaw/EGM.md) — OpenClaw workspace template renderer and `openclaw.json` bootstrapper (`bootstrap.py`), plus on-demand Serena Rust LSP MCP launcher (`serena_mcp.sh`).
  - [`./science-protocol/EGM.md`](./science-protocol/EGM.md) — External Tier-E empirical pre-registration specification (`PROTOCOL.toml`), domain anti-pseudoscience adapters (`adapters.py`), and dry-run/live pilot runner (`run_pilot.py`) coupling falsifiers `F1`–`F5` strictly outside `book-src/`.
- Corpus & graph utilities (`_stoch_corpus.py`):
  - Regexes & HTTP/git helpers: `QUOTIENT_BQ_RE`, `CITE_YEAR_RE`, `http_json`, `resolve_out_dir`, `git_head`, `clean_md_inline` (`[_stoch_corpus.py:QUOTIENT_BQ_RE]`, `[_stoch_corpus.py:http_json]`, `[_stoch_corpus.py:git_head]`).
  - Citation & Part V graph builders: `extract_cite_keys`, `extract_claim_source_key`, `group_source_aliases`, `chapter_part`, `chapter_file`, `parse_table_b1_orders`, `populate_part_v_parents`, `compute_g1_and_j73_edges` (`[_stoch_corpus.py:parse_table_b1_orders]`, `[_stoch_corpus.py:populate_part_v_parents]`, `[_stoch_corpus.py:compute_g1_and_j73_edges]`).
- Web & PWA asset builder (`build_web_assets.py`):
  - Constants & catalogs: `ROOT`, `BOOK_SRC`, `THEME_DIR`, `MODULES_DIR`, `APP_B`, `APP_C`, `APP_D`, `APP_G`, `WASM_TARGET`, `WASM_BUDGET` (`16384`), `COLLISION_SYMBOLS`, `PART_VI_VII_PAIRS`, `DOORS`, `LEAN_CHAPTER_MAP`, `FALSIFIERS_CATALOG`, `REFUSALS_CATALOG`, `BRAKES_CATALOG`, `COMPANION_ROOMS` (`[build_web_assets.py:WASM_BUDGET]`, `[build_web_assets.py:DOORS]`, `[build_web_assets.py:COMPANION_ROOMS]`).
  - Builders & CLI: `build_atlas_json`, `build_provenance_json`, `build_companion_json`, `main` with positional `out_dir` (default `'book'`) and `--build-wasm` (`[build_web_assets.py:build_atlas_json]`, `[build_web_assets.py:build_provenance_json]`, `[build_web_assets.py:build_companion_json]`, `[build_web_assets.py:main]`, `[build_web_assets.py:--build-wasm]`).
- Environment doctor (`doctor.py`):
  - `REPO_ROOT`, `collect_report() -> dict[str, Any]`, `main(argv: list[str] | None = None) -> int` with `--json` and `--strict` (`[doctor.py:collect_report]`, `[doctor.py:main]`, `[doctor.py:--json]`, `[doctor.py:--strict]`).
- Step-3 routing verifier (`verify_step3_routing.py`):
  - State/outcome constants (`ATTESTED`, `UNVERIFIED`, `L_GT_C`, `L_EQ_C_LT_U`, `U_LE_C`, `STRADDLE`, `ORDERINGS`, `III_A`, `III_B`, `ESCALATE`, `I_A`, `I_B`, `II`, `REFUSE`), `route(state) -> str`, `states() -> list[tuple]`, `check() -> tuple[list, dict]`, `main() -> int` (`[verify_step3_routing.py:ATTESTED]`, `[verify_step3_routing.py:route]`, `[verify_step3_routing.py:check]`, `[verify_step3_routing.py:main]`).
- Translation packaging & validation (`pack_edition.py`):
  - Configuration & path constants: `ROOT`, `BOOK_SRC`, `WORK_ROOT`, `EDITIONS_DIR`, `SUPPORTED_LANGS`, `CJK_LANGS`, `EXPECTED_FILE_COUNT`, `TARGET_SCRIPT_PATTERNS`, `ENGLISH_FUNCTION_WORDS`, `PT_PT_FORBIDDEN_WORDS` (`[pack_edition.py:ROOT]`, `[pack_edition.py:SUPPORTED_LANGS]`, `[pack_edition.py:EXPECTED_FILE_COUNT]`).
  - Regex constants for structural extraction: `SVG_BLOCK_RE`, `FENCE_BLOCK_RE`, `INLINE_CODE_RE`, `DISPLAY_MATH_RE`, `INLINE_MATH_RE`, `MD_LINK_RE`, `FIG_REF_RE`, `LOGO_FIGURE_RE`, `HTML_ID_RE`, `HTML_CLASS_RE`, `HTML_A_HREF_RE`, `HTML_IMG_SRC_RE`, `HTML_TAG_RE`, `STYLE_BLOCK_RE`, `BEGIN_ENV_RE`, `END_ENV_RE`, `PART_V_BQ_RE` (`[pack_edition.py:SVG_BLOCK_RE]`, `[pack_edition.py:PART_V_BQ_RE]`).
  - `ValidationReport` — dataclass collecting `[rel_path] msg` errors via `add(rel_path, msg)` and exposing `ok` (`[pack_edition.py:ValidationReport]`).
  - CLI flags (mutually exclusive, one required via `build_parser()` / `main()`):
    - `--prepare-bib LANG` (`[pack_edition.py:--prepare-bib]`, `[pack_edition.py:cmd_prepare_bib]`)
    - `--validate-file LANG FILENAME` (`[pack_edition.py:--validate-file]`, `[pack_edition.py:cmd_validate_file]`)
    - `--validate LANG` (`[pack_edition.py:--validate]`, `[pack_edition.py:cmd_validate]`)
    - `--pack LANG` (`[pack_edition.py:--pack]`, `[pack_edition.py:cmd_pack]`)
  - Validation & helper functions: `validate_lang`, `expected_relative_files`, `normalize_rel_filename`, `read_utf8`, `blank_preserving_newlines`, `extract_svg_visible_text`, `svg_signature`, `mask_code`, `extract_math_metrics`, `extract_tables`, `extract_relative_links`, `strip_non_prose_for_lexical_checks`, `check_english_leakage`, `check_pt_br_locale`, `check_target_script`, `check_length_ratio`, `validate_svg_file`, `check_part_v_and_spine`, `check_index_html`, `validate_markdown_file`, `validate_one_file`, `run_full_validation`, `_verify_tar_xz` (`[pack_edition.py:validate_markdown_file]`, `[pack_edition.py:validate_svg_file]`, `[pack_edition.py:run_full_validation]`, `[pack_edition.py:_verify_tar_xz]`).

## Invariants

- `_stoch_corpus.http_json` uses `urllib.request.ProxyHandler({})` (`_NO_PROXY_OPENER`) to bypass proxies; `chapter_part` maps chapters deterministically (`Prologue`, `I`–`VII`, `Other`); `compute_g1_and_j73_edges` sorts orders by `ch`, computes `G1` transitive closure, and emits `P_7 □ J(7,3)` edges only for same-stratum triples with `len(ta & tb) == 2` or adjacent strata (`abs delta == 1`) with matching Vandermonde regime (`[_stoch_corpus.py:_NO_PROXY_OPENER]`, `[_stoch_corpus.py:chapter_part]`, `[_stoch_corpus.py:compute_g1_and_j73_edges]`).
- `build_web_assets.py` enforces `stoch_abi.wasm` presence and byte size `<= WASM_BUDGET` (`16384`), requires unique Appendix D row matches (`len(rows) == 1`) and matching Appendix C `sourceKey` for every `COMPANION_ROOMS` evidence item, requires every referenced chapter in `COMPANION_ROOMS` to exist in `book-src/`, and preserves/injects image dimensions in `_optimize_plates` (emitting `480w` WebP `srcset` only when `orig_w > 480`) (`[build_web_assets.py:WASM_BUDGET]`, `[build_web_assets.py:_resolve_room_evidence]`, `[build_web_assets.py:build_companion_json]`, `[build_web_assets.py:_optimize_plates]`).
- `doctor.py` requires `python3 >= (3, 12)` and `node` major `>= 22`, flags mismatches against `formal/lean/lean-toolchain`, and exits `1` on `required_failures > 0` or any failure under `--strict` (`[doctor.py:collect_report]`, `[doctor.py:main]`).
- `verify_step3_routing.py` exhaustively evaluates all 64 tuples from `states()` via lexicographic `route()` and verifies invariants `I1` (totality), `I2` (precedence), `I3` (no leakage), `I4` (no false probe), and `I5` (no zero-probe) with zero third-party dependencies (`[verify_step3_routing.py:route]`, `[verify_step3_routing.py:check]`).
- `validate_lang` requires `lang` to be in `SUPPORTED_LANGS`, raising `ValueError` otherwise (`[pack_edition.py:validate_lang]`).
- `expected_relative_files` requires `BOOK_SRC` to exist and the sorted union of `book-src/*.md` and `book-src/figures/*.svg` to equal `EXPECTED_FILE_COUNT` (143) (`[pack_edition.py:expected_relative_files]`).
- `normalize_rel_filename` rejects absolute paths and `".."` path segments (`[pack_edition.py:normalize_rel_filename]`).
- `svg_signature` requires the parsed XML root local tag to be `"svg"` (`[pack_edition.py:svg_signature]`).
- `mask_code` requires an even count of `^``` ` delimiter lines and exact parity between raw backticks (outside fences) and `2 * len(inline_spans)` (`[pack_edition.py:mask_code]`).
- `extract_math_metrics` requires even `$$` counts, even inner `$` counts in display blocks, even `$` counts per non-empty paragraph, zero stray `$` outside math spans, matched `\(`/`\)` and `\[`/`\]` counts, and identical `\begin{...}`/`\end{...}` environment multisets (`[pack_edition.py:extract_math_metrics]`).
- `check_english_leakage` flags prose blocks (or individual table rows when a table has `>= 3` `|`-prefixed lines) of `>= 14` ASCII words containing `>= 5` `ENGLISH_FUNCTION_WORDS` at ratio `>= 0.17` (`[pack_edition.py:check_english_leakage]`).
- `check_pt_br_locale` rejects `PT_PT_FORBIDDEN_WORDS` outside quotes/code/URLs while exempting `ex post facto` and `ipso facto` (`[pack_edition.py:check_pt_br_locale]`).
- `check_target_script` requires `>= 2` script characters for SVGs or `>= 20` for Markdown in `TARGET_SCRIPT_PATTERNS` languages, plus `>= 10` Kana characters for non-SVG `ja` files (`[pack_edition.py:check_target_script]`).
- `check_length_ratio` enforces `tgt_len / src_len` within `[0.15, 3.5]` for `CJK_LANGS` and `[0.35, 3.5]` otherwise when `src_len > 0` (`[pack_edition.py:check_length_ratio]`).
- `validate_svg_file` requires non-empty valid XML matching source `viewBox` and `id` multiset, plus passing SVG text ratio, target script, and `pt-BR` checks (`[pack_edition.py:validate_svg_file]`).
- `check_part_v_and_spine` requires numbered chapters `>= 01` to have 3 numbered outcomes under the first `##` heading, chapters `51`–`85` to preserve their `>` blockquote (`Quotient SiRj`, anchor `Ta*`, `Chapter NN`, signature, fiber count, and `endo`/`exo` split via `PART_V_BQ_RE`), and chapters `86`–`99` to carry no `^>\s*(?:Quotient\s+\`?S[1-7]R[1-5]|Layer\s+\d+\s+of\s+Part\s+V)\b` blockquote (`[pack_edition.py:PART_V_BQ_RE]`, `[pack_edition.py:check_part_v_and_spine]`).
- `check_index_html` and `validate_markdown_file` require `index.md` HTML `id`/normalized `class`/`<a href>`/`<img src>` parity, exact `stoch-logo-figure` and inline SVG count/`viewBox`/`id` parity, code/math/link/figure/table structural parity, and verbatim `- **` bibliography lines in `appendix-c-sources.md` (`[pack_edition.py:check_index_html]`, `[pack_edition.py:validate_markdown_file]`).
- `_verify_tar_xz` requires every archive member to be a safe regular file without path traversal, matching `member.size`, and matching `expected` in exact sorted order; `cmd_pack` aborts before writing if full validation fails and packs USTAR/xz `preset=6` with normalized metadata (`mtime=0`, `uid=0`, `gid=0`, `mode=0o644`) via atomic `os.replace` (`[pack_edition.py:_verify_tar_xz]`, `[pack_edition.py:cmd_pack]`).

## Side Effects

- `_stoch_corpus.py` prepends `.agents/scripts` to `sys.path` on import, runs `git rev-parse --short HEAD` (`git_head`), issues HTTP requests via `_NO_PROXY_OPENER` (`http_json`), and mutates `orders_map` entries in `populate_part_v_parents` (`[_stoch_corpus.py:_SCRIPTS_DIR]`, `[_stoch_corpus.py:git_head]`, `[_stoch_corpus.py:http_json]`, `[_stoch_corpus.py:populate_part_v_parents]`).
- `build_web_assets.py` optionally runs `cargo build --release --offline --locked -p stoch-abi --target wasm32-unknown-unknown` (`--build-wasm`), copies shell/MathJax/PWA/JS/WASM assets into `out_dir`, writes `atlas.json`, `provenance.json`, `companion.json`, and `offline-manifest.json`, compacts CSS in place, converts `plates/*.jpg` to WebP via PIL, and rewrites HTML references in `out_dir` (`[build_web_assets.py:main]`, `[build_web_assets.py:_compact_theme_css]`, `[build_web_assets.py:_optimize_plates]`).
- `doctor.py` spawns `--version`/`version --client` subprocesses across toolchain binaries, reads `formal/lean/lean-toolchain`, and prints JSON or a diagnostic table to stdout (`[doctor.py:_cmd_version]`, `[doctor.py:main]`).
- `verify_step3_routing.py` prints state counts and invariant pass/fail status to stdout (`[verify_step3_routing.py:main]`).
- Module import in `pack_edition.py` opens and parses `.github/checks/publishing.toml` (`[pack_edition.py:_PUB]`).
- `expected_relative_files` and validation functions read directory listings and UTF-8 files under `book-src/` and `target/translation-work/<lang>/` (`[pack_edition.py:expected_relative_files]`, `[pack_edition.py:validate_one_file]`).
- `cmd_prepare_bib` creates `target/translation-work/<lang>/`, copies `book-src/appendix-c-sources.md` via `shutil.copy2`, and prints translatable lines to stdout (`[pack_edition.py:cmd_prepare_bib]`).
- `cmd_validate_file` and `cmd_validate` write validation results to stdout or errors to stderr (`[pack_edition.py:cmd_validate_file]`, `[pack_edition.py:cmd_validate]`).
- `_verify_tar_xz` creates and cleans up a temporary extraction directory (`tempfile.TemporaryDirectory`) to verify every extracted archive member (`[pack_edition.py:_verify_tar_xz]`).
- `cmd_pack` creates `translations/editions/`, writes a temporary `.tar.xz` file (`translations/editions/.<lang>.tar.xz.tmp.<pid>`), verifies it, atomically replaces `translations/editions/<lang>.tar.xz` via `os.replace`, and unlinks the temporary archive on cleanup (`[pack_edition.py:cmd_pack]`).

## Verification

- Run: `ruff check tools/`
- Run: `python3 -m coverage run -m unittest discover -s tools -p "test_*.py" && python3 -m coverage report`
