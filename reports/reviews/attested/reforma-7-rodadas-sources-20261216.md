# Blind Review — 7-Round Reform Program Sources & Epistemology

- **Specialist:** `philosophy-sources`
- **Leontief Verdict:** `CLEAN`
- **Target File(s):** `book-src/29-aim-and-the-three-planes.md`, `book-src/appendix-c-sources.md`, `book-src/appendix-d-claim-ledger.md`, `book-src/03-the-biggest-number-in-the-room.md`, `book-src/21-mechanics-determinism-chaos.md`, `book-src/84-s7-r4-legal-epistemic-exposure.md`, `book-src/96-arrows-that-bend-the-strata.md`, `book-src/appendix-e-lexicon.md`, `book-src/appendix-g-glossary.md`

## Audited Central Thesis

Commit `6150c6b5` integrates nine externally verified primary sources into Appendix C and Appendix D alongside disambiguations of Beer (1972 vs. 1979), Werner Ulrich (1983) vs. Michael Ulrich (2017), Anderson–Morley (1985) undirected Laplacian scope boundaries, Newhouse–Ruelle–Takens (1978) $m \ge 3$ torus fragility, and Hespanha–Morse (1999) / Liberzon (2003) dwell-time conditions under `AGENTS.md` §IV discipline.

## Findings

No verified defects within this specialist's scope.

## Verification

- `git show 6150c6b5 -- book-src/` -> exit `0`; inspected every prose, bibliography, ledger, lexicon, and glossary hunk across `9` modified manuscript files.
- `python3 .agents/scripts/check_style_and_citations.py` -> exit `0` (`PASS`: `146` files scanned, `207` DOIs / `94` arXiv checked).
- `python3 .agents/scripts/check_crossrefs.py --markdown` -> exit `0` (`PASS`: `129` files scanned).
- External bibliography and ledger verification executed via `search_web` against `book-src/appendix-c-sources.md` and `book-src/appendix-d-claim-ledger.md`.
- **Target Anchors Inspected:**
  - `book-src/03-the-biggest-number-in-the-room.md:221`, `book-src/21-mechanics-determinism-chaos.md:168`, `book-src/29-aim-and-the-three-planes.md:166`, `book-src/84-s7-r4-legal-epistemic-exposure.md:50`, `book-src/96-arrows-that-bend-the-strata.md:17`
  - `book-src/appendix-c-sources.md:360`, `book-src/appendix-d-claim-ledger.md:150`, `book-src/appendix-e-lexicon.md:174`, `book-src/appendix-g-glossary.md:145`

| Source | Target Location (`file:line`) | App. C / App. D | External Check | Notes |
| :--- | :--- | :--- | :--- | :--- |
| Ohno (1988) | `book-src/03-the-biggest-number-in-the-room.md:221` | `C:821` / `D:462` | `VERIFIED-EXTERNAL` | TPS *Muda*/*Muri*/*Mura* triad |
| Shewhart (1931); Deming (1986) | `book-src/03-the-biggest-number-in-the-room.md:221` | `C:968,362` / `D:463` | `VERIFIED-EXTERNAL` | Assignable causes; Point 11 quotas |
| Newhouse, Ruelle, & Takens (1978) | `book-src/21-mechanics-determinism-chaos.md:168` | `C:802` / `D:464` | `VERIFIED-EXTERNAL` | $m \ge 3$ torus $C^2$ fragility |
| Dejours (1993); Wisner (1995) | `book-src/29-aim-and-the-three-planes.md:166` | `C:360,1078` / `D:465` | `VERIFIED-EXTERNAL` | *Travail prescrit* vs. *travail réel* |
| Werner Ulrich (1983); Michael Ulrich (2017) | `book-src/29-aim-and-the-three-planes.md:166`; `book-src/84-s7-r4-legal-epistemic-exposure.md:50` | `C:1036` / `D:466` | `VERIFIED-EXTERNAL` | Critical Systems Heuristics framework |
| Hespanha & Morse (1999); Liberzon (2003) | `book-src/96-arrows-that-bend-the-strata.md:17` | `C:515,669` / `D:467` | `VERIFIED-EXTERNAL` | Switched average dwell-time guard |
| Anderson & Morley (1985) | `book-src/96-arrows-that-bend-the-strata.md:17`; `book-src/appendix-g-glossary.md:145` | `C:179` / `D:468` | `VERIFIED-EXTERNAL` | Simple undirected Laplacian bound |
