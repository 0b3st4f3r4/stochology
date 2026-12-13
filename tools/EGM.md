# Translation Packaging & Validation Tools (`tools`)

## Overview

Pure Python standard-library tooling supporting translated Stochology edition workflows in `target/translation-work/<lang>/`, deterministic archive packaging into `translations/editions/<lang>.tar.xz`, and web asset generation (`atlas.json`, `provenance.json`, `companion.json`, and `offline-manifest.json` via `build_web_assets.py`). `pack_edition.py` prepares `appendix-c-sources.md` while preserving verbatim bibliography entries, validates translated Markdown and SVG files losslessly against `book-src/` using configuration from `.github/checks/publishing.toml`, and packs verified editions into reproducible USTAR `.tar.xz` archives. `build_web_assets.py` also generates `assets/data/companion.json` (`FALSIFIERS_CATALOG`, `REFUSALS_CATALOG`, `BRAKES_CATALOG`, and `S1`–`S7` working rooms) by resolving every evidence item verbatim against `appendix-d-claim-ledger.md` and `appendix-c-sources.md` (failing closed on missing/ambiguous matches).

## Interface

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

- `validate_lang` requires `lang` to be in `SUPPORTED_LANGS`, raising `ValueError` otherwise (`[pack_edition.py:validate_lang]`).
- `expected_relative_files` requires `BOOK_SRC` to exist and the sorted union of `book-src/*.md` and `book-src/figures/*.svg` to equal `EXPECTED_FILE_COUNT` (138) (`[pack_edition.py:expected_relative_files]`).
- `normalize_rel_filename` rejects absolute paths and `".."` path segments (`[pack_edition.py:normalize_rel_filename]`).
- `svg_signature` requires the parsed XML root local tag to be `"svg"` (`[pack_edition.py:svg_signature]`).
- `mask_code` requires an even count of `^``` ` delimiter lines and exact parity between raw backticks (outside fences) and `2 * len(inline_spans)` (`[pack_edition.py:mask_code]`).
- `extract_math_metrics` requires even `$$` counts, even inner `$` counts in display blocks, even `$` counts per non-empty paragraph, zero stray `$` outside math spans, matched `\(`/`\)` and `\[`/`\]` counts, and identical `\begin{...}`/`\end{...}` environment multisets (`[pack_edition.py:extract_math_metrics]`).
- `check_english_leakage` flags prose blocks (or individual table rows when a table has `>= 3` `|`-prefixed lines) of `>= 14` ASCII words containing `>= 5` `ENGLISH_FUNCTION_WORDS` at ratio `>= 0.17` (`[pack_edition.py:check_english_leakage]`).
- `check_pt_br_locale` rejects `PT_PT_FORBIDDEN_WORDS` outside quotes/code/URLs while exempting `ex post facto` and `ipso facto` (`[pack_edition.py:check_pt_br_locale]`).
- `check_target_script` requires `>= 2` script characters for SVGs or `>= 20` for Markdown in `TARGET_SCRIPT_PATTERNS` languages, plus `>= 10` Kana characters for non-SVG `ja` files (`[pack_edition.py:check_target_script]`).
- `check_length_ratio` enforces `tgt_len / src_len` within `[0.15, 3.5]` for `CJK_LANGS` and `[0.35, 3.5]` otherwise when `src_len > 0` (`[pack_edition.py:check_length_ratio]`).
- `validate_svg_file` requires non-empty valid XML matching source `viewBox` and `id` multiset, plus passing SVG text ratio, target script, and `pt-BR` checks (`[pack_edition.py:validate_svg_file]`).
- `check_part_v_and_spine` requires numbered chapters `>= 01` to have 3 numbered outcomes under the first `##` heading, chapters `51`–`85` to preserve their `>` blockquote (`Layer NN`, `Chapter NN`, guard triple, signature), and chapters `86`–`99` to carry no `^>\s*Layer\s+\d+\s+of\s+Part\s+V` blockquote (`[pack_edition.py:check_part_v_and_spine]`).
- `check_index_html` and `validate_markdown_file` require `index.md` HTML `id`/normalized `class`/`<a href>`/`<img src>` parity, exact `stoch-logo-figure` and inline SVG count/`viewBox`/`id` parity, code/math/link/figure/table structural parity, and verbatim `- **` bibliography lines in `appendix-c-sources.md` (`[pack_edition.py:check_index_html]`, `[pack_edition.py:validate_markdown_file]`).
- `_verify_tar_xz` requires every archive member to be a safe regular file without path traversal, matching `member.size`, and matching `expected` in exact sorted order; `cmd_pack` aborts before writing if full validation fails and packs USTAR/xz `preset=6` with normalized metadata (`mtime=0`, `uid=0`, `gid=0`, `mode=0o644`) via atomic `os.replace` (`[pack_edition.py:_verify_tar_xz]`, `[pack_edition.py:cmd_pack]`).

## Side Effects

- Module import opens and parses `.github/checks/publishing.toml` (`[pack_edition.py:_PUB]`).
- `expected_relative_files` and validation functions read directory listings and UTF-8 files under `book-src/` and `target/translation-work/<lang>/` (`[pack_edition.py:expected_relative_files]`, `[pack_edition.py:validate_one_file]`).
- `cmd_prepare_bib` creates `target/translation-work/<lang>/`, copies `book-src/appendix-c-sources.md` via `shutil.copy2`, and prints translatable lines to stdout (`[pack_edition.py:cmd_prepare_bib]`).
- `cmd_validate_file` and `cmd_validate` write validation results to stdout or errors to stderr (`[pack_edition.py:cmd_validate_file]`, `[pack_edition.py:cmd_validate]`).
- `_verify_tar_xz` creates and cleans up a temporary extraction directory (`tempfile.TemporaryDirectory`) to verify every extracted archive member (`[pack_edition.py:_verify_tar_xz]`).
- `cmd_pack` creates `translations/editions/`, writes a temporary `.tar.xz` file (`translations/editions/.<lang>.tar.xz.tmp.<pid>`), verifies it, atomically replaces `translations/editions/<lang>.tar.xz` via `os.replace`, and unlinks the temporary archive on cleanup (`[pack_edition.py:cmd_pack]`).

## Verification

- Run: `python3 -m py_compile tools/pack_edition.py tools/build_web_assets.py && python3 -m unittest tools/test_platform.py`
