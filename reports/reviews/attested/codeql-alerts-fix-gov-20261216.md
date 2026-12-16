# Blind Review — CodeQL Security Fixes Governance, Web & Python

- **Specialist:** `redteam-gov`
- **Leontief Verdict:** `CLEAN`
- **Target File(s):** `.github/checks/_pdf_covers.py`, `theme/modules/scholar-tools.js`, `tools/helm/stochology-stack/files/query_gateway.py`, `tools/helm/stochology-stack/files/EGM.md`

## Audited Central Thesis

Commit `9691abdf` resolves CodeQL alerts across the Python query gateway CORS parser (rejecting CR/LF and non-ASCII port digits while reconstructing `Access-Control-Allow-Origin` from allowlist patterns), `scholar-tools.js` (`LANGS` lookup and control-char-stripped scheme check before `setAttribute("href", url)`), `_pdf_covers.py` local panel/triad variable names, and `EGM.md`.

## Findings

No verified defects within this specialist's scope.

## Verification

- `git show 9691abdf` — exited `0`; verified byte-for-byte HTML/SVG equivalence in `_pdf_covers.py`, `resolve_allowed_cors_origin` CR/LF and `isascii()` port validation in `query_gateway.py` (including `'http://127.0.0.1:\xb2'` returning `None`), and `LANGS` + scheme check in `scholar-tools.js`.
- `python3 .github/checks/structure.py` — exited `0`; `all structural gates pass`.
- `python3 .agents/scripts/check_egm_drift.py` — exited `0`; `Status: PASS` across `44` active `EGM.md` files (`3055` refs, `0` drift findings).
- `ruff check .github/checks/_pdf_covers.py tools/helm/stochology-stack/files/query_gateway.py` — exited `0`; `All checks passed!`.
- **Inspected Anchors:**
  - `tools/helm/stochology-stack/files/query_gateway.py:78`, `tools/helm/stochology-stack/files/query_gateway.py:103`, `tools/helm/stochology-stack/files/query_gateway.py:1181`
  - `tools/helm/stochology-stack/files/EGM.md:14`, `tools/helm/stochology-stack/files/EGM.md:37`
  - `theme/modules/scholar-tools.js:177`, `.github/checks/_pdf_covers.py:992`, `.github/checks/_pdf_covers.py:1295`
