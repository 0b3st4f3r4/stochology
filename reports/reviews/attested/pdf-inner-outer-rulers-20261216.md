# Review Report — Commit `cf1d2173` (Inner-Chapter & Outer Ch. 00..99 PDF Margin Rulers)

- **Specialist:** `redteam-gov`
- **Date (UTC/Local):** `2026-12-16 08:32 UTC` (`2026-12-16 05:32 -03`)
- **Target File(s):** `.github/checks/_pdf_binary.py`, `.github/checks/build_pdf.py`, `tools/test_platform.py`
- **Leontief Verdict:** `CLEAN` (verified across unit tests, Ruff lint, full 1,389-page Chromium PDF collision scan, and visual inspection)

## Audited Central Thesis

Commit `cf1d2173` (`3 files`, `+264/-109`) updates the Stochology PDF margin rulers so inner binding margins display a per-chapter/section `0`–`1` scale and outer fore-edge margins display an all-chapters `0`–`1` scale spanning Chapter `00` through Chapter `99`. In `.github/checks/_pdf_binary.py:377`, `_compute_ruler_chapter_labels` adds adaptive decimal precision and `_apply_margin_rulers` aligns inner/outer rulers via `left_is_inner = is_recto != is_rtl` across LTR and RTL spreads. In `.github/checks/build_pdf.py:2132`, `compute_pdf_ruler_plan` builds per-section ranges and restricts the outer book ruler to numbered chapters `00`–`99`. Updated geometry and stamping tests reside in `tools/test_platform.py:1338`.

## Findings

No defects found.

## Verification

- `python3 -m unittest tools/test_platform.py -v`: **59/59 passed**, including updated `test_pdf_margin_ruler_plan_and_labels` and `test_pdf_margin_rulers_binary_stamp_ltr_rtl_and_grain_chain` (`tools/test_platform.py:1338`).
- `ruff check .github/checks/_pdf_binary.py .github/checks/build_pdf.py tools/test_platform.py`: **All checks passed**.
- Full English LTR Chromium PDF build (`en`): **1,389 pages** (`34,170.0 KiB`, `1,367` ruler pages, `1,080` Ch. `00`–`99` outer ruler pages) with **0 collisions** across all pages (`min_left_clr=8.32pt` on p. 36, `min_right_clr=8.02pt` on p. 785).
- Visual inspection of rendered 180 DPI PNGs confirmed exact verso/recto swapping and boundary continuity on Prologue p. 14–15, Ch. `99` closing page p. 1107 (`1` on both inner and outer margins), and Part VII Conclusion p. 1108 (inner `0`–`0.333` only, no outer book ruler).

Human Review Attestation:

- Reviewed-By: Silvano Neto
- Review-Date: 2026-12-16
- Disposition: User-authorized inner-chapter and outer-book PDF margin rulers
