# Stochology Roadmap

This roadmap tracks the delivered baseline and upcoming milestones across the Stochology manuscript, twelve-language editions, machine-checked formal proofs, normative core, web and PDF publishing, and custody/lakehouse infrastructure. All work remains strictly subordinate to [`AGENTS.md`](AGENTS.md) (`Book -> Core` authority and non-compensatory Leontief governance, without scalar completion percentages or weighted progress scores).

## Delivered Baseline (2026-12-13)

| Workstream | Status | Verified Scope |
| :--- | :--- | :--- |
| **Manuscript & Architecture** | Delivered | Prologue (`00`), 99 numbered chapters (`01`–`99`), Appendices `A`–`G`, Part V `Quotient-1` reform (`S1R1`–`S7R5`, 35 canonical quotients indexing 245 configurations), CD-1 strict `TTS > TTR_eff` reconciliation across prose, figures, and `AGENTS.md` Prop 2, Part II mathematical and physical expansions (`14`, `21`–`23`), Chs `41` & `57` Limit Clause / `mbC` / `Homeo+` OLC group / `LPA2v`-to-`FDE`/`mbC` bridge, Appendices `A`, `C`, `G` sync (12 new Part II/paraconsistent primary sources verified; zero open Layer-0 or Appendix C gaps), PDF TeX fixes (Ch `14` iterated signature and Ch `22` Planck-`h` `S_BH`), `science-rigor` anti-pseudoscience demarcation locks & tied bottleneck set, 13 notation collision families, Freirean spiral pedagogy, Arrow Test, cognitive precarization, Onda 1–3 falsifiers, Waves P0–P4, and 106 H1-aligned hero SVGs. |
| **Multilingual Publishing & Web/PWA** | Delivered | Offline PWA, 12-module Interactive Companion (WASM Triad Lab, 35-order Atlas, Scholar Tools, Anagnorisis), OKLCH light-spectrum theme, Tier 0–3 10-bits/s UI/UX, deduplicated top/bottom navigation bars, mobile touch gestures, verified English web (`surface: ok`, 35 quotient pages) and rebuilt English PDF (`1233` pages at Horizon 1 freeze `bec6a41c`), and 11 translated edition archives (`af`, `ar`, `de`, `es`, `fr`, `hi`, `it`, `ja`, `pt-BR`, `ru`, `zh-CN`) with translated hero SVGs syncing `CD-1` + Plan `B1`–`B4` + verbatim bibliography (`C2` `afaf40ec`, `C2b` `a6cb82d7`, `8a19f05e`, and all 11 web builds landed on `main`). |
| **Normative Core & WASM Parity** | Delivered | Zero-dependency `#![no_std]` Pure-TCB core, paraconsistent `LPA2v`-to-`FDE`/`mbC` bridge and Limit Clause Contract, CD-1..CD-4 enforcement across core, linear-memory WASM ABI v1, and 60 conformance vectors, `AxisMask` and FWER `binding_set_within` on `Diagnosis` (Rust, Lean 4, TS), external Tier-E science protocol & anti-pseudoscience adapters, isolated host runtime with two-tape durable custody and threshold signing, TS/Node parity adapter with 14-point mutation harness, and three cross-language optimization passes. |
| **Machine-Checked Proofs (Lean 4)** | Delivered | `3,546` zero-Mathlib theorems / `2,605` defs across 39 invariant modules (including `MathParaconsistentBridge.lean` with `stepParaconsistent` aligned to `tts <= ttrEff`, `AxisMask`/`binding_set_within`, and Candidate A dead-surface pruning of `didAllowed`, `ReserveDynamics.new`, `crossWitnessMedian`, and `mathlib_smoke`) and `420` Mathlib theorems / `81` defs across 15 continuous-analysis modules built with warnings as errors, meta-level axiom audits (zero `sorryAx`, standard axioms only), 60-vector conformance, and `G1` DAG / cone-homomorphism parity. |
| **Lakehouse & Observability** | Delivered | Medallion Lakehouse (DuckDB and pgvector), Helm stack release 0.5.0 (VictoriaMetrics, Grafana, Loki, and read-only federated Query Gateway with Tier 0–3 Dark Cockpit UI), Linux/macOS portability, and retirement of legacy graph-DB tooling. |
| **Governance & CI Security** | Delivered | Layer-0 deterministic verification gauntlet, `verify_formal_invariants.py` synced to `36` Int fields / `60` vectors, attested blind-review artifacts for Plan A–C and `science-rigor`, 41 active architecture contracts ([`EGM.md`](EGM.md)), SHA-pinned CI workflows, static/supply-chain/secret/zizmor gates, and GitHub `owner` / `developer` / `viewer` custody roles. |

## Horizon Sequencing & Exit Gates

Horizons follow the `Book -> Core -> Derived Editions -> External Custody -> Ecosystem` dependency chain so every downstream artifact freezes strictly after its upstream authority settles:

| Horizon | Primary Focus | Upstream Dependency | Categorical Exit Gate |
| :--- | :--- | :--- | :--- |
| **Horizon 1 (Delivered 2026-12-13, `bec6a41c`)** | Authoritative English freeze, 41-contract `EGM.md` resync & trunk hygiene, reflexive self-audit of Stochology's own metrics, chapter-by-chapter high-school-entry epistemic audit, fresh Part V audit (`P5`), advisory notation sweep, and historical custody closure | Verified `main` baseline (`00737ccb` `CD-1..CD-4`, paraconsistent bridge, Plan `B1`–`B4`, `science-rigor`, PDF TeX fixes; `C2` `afaf40ec`, `C2b` `a6cb82d7`, `8a19f05e` 11-edition sync + 11 web builds; and `0e992067`) | Delivered at `bec6a41c`: `41/41` `EGM.md` + `check_egm_drift.py`, `74190524` `D10` attested, H1.3 reflexive audit + patches, `P5` `S1`–`S7` + Age-14 `00`–`99`/`A`–`G` + H1.6 disambiguation, `8/8` Layer-0, and `1233`-page English PDF |
| **Horizon 2 (Now)** | 12-language full-corpus freeze, all 11 translated PDFs, local build/lakehouse readiness, and independent multi-maintainer custody | Frozen Horizon 1 English baseline (`bec6a41c`) and `C2` 11-edition sync (`CD-1`, Plan `B1`–`B4`, verbatim bibliography, hero SVGs) | All 12 web and PDF editions parity-verified against frozen English prose (closing pre-`5739dadb` diffs and Horizon 1 freeze), corpus chunks vectorized (`1286/1286` in `target/lakehouse/`, synced to pgvector on seed), local Chromium/Snap & `PRE_COMMIT_HOME` (`D14`) guards verified, and first independently co-signed non-author blind review cycle archived |
| **Horizon 3 (Next)** | Tagged DOI releases, external empirical pre-registration, and multi-language ABI v1 ecosystem | Horizon 2 12-language freeze and independent blind review | Tagged archival release published, external Tier-E empirical pre-registrations live outside manuscript prose, and multi-language ABI v1 reference consumers verified against 60 conformance vectors and 14-point mutation harness |

## Horizon 1: Authoritative English Freeze & Parity (Delivered 2026-12-13, `bec6a41c`)

- **41-Contract `EGM.md` Resync & Trunk Hygiene:** Resynchronized all `41/41` active [`EGM.md`](EGM.md) contracts (including `tools/science-protocol/EGM.md`) to zero drift under `check_egm_drift.py` and verified trunk hygiene.
- **Reflexive Audit of Stochology's Own Metrics (`H1.3`):** Applied Stochology's measurement and reflexivity criteria (Goodhart resistance, Reflexive Brake 4, and the 10-bits/s attention bound) across structural gates, custody thresholds, review rubrics, and observability/lakehouse indicators, landing the resulting audit and patches.
- **Chapter-by-Chapter Epistemic & Pedagogical Audit (Age-14 Baseline):** Audited the manuscript (`00`–`99` and Appendices `A`–`G`) against the high-school-entry baseline and grounded prerequisite concepts and conceptual bridges in English prose prior to multilingual freeze.
- **Fresh Part V Cross-Stratum Audit (`P5`):** Re-audited Strata `S1`–`S7` (`51`–`85`) from scratch against the `Quotient-1` (`7x35 -> 7x5`) and `CD-1` baseline via Layer-0 gates and fresh blind specialist cells.
- **Advisory Notation Disambiguation Sweep (`H1.6`):** Tightened local disambiguation across collision-family hotspots (`H`, `\Lambda`, `\kappa`, `S`, `rho`, `R`, `W/M`, `alpha`, and `tau`) across chapters and Appendices `A`, `B`, `F`, and `G` inside the anti-Compliance-DoS diff budget.
- **Historical Custody Provenance Closure (`74190524`):** Archived an owner-signed provenance attestation closing `D10` on the historical `Quotient-1` commit (`74190524`) without rewriting published trunk history.
- **Exit Gate (Delivered 2026-12-13, `bec6a41c`):** `41/41` `EGM.md` contracts + `check_egm_drift.py` green, `74190524` (`D10`) attested, H1.3 reflexive audit + patches landed, `P5` (`S1`–`S7`) + Age-14 (`00`–`99`/`A`–`G`) + H1.6 disambiguation integrated, `8/8` Layer-0 checks green, and `1233`-page English PDF rebuilt.

## Horizon 2: 12-Language Full-Corpus Freeze, Platform Readiness & Independent Custody (Now)

- **Full-Corpus 11-Edition Parity & All 11 Translated PDFs:** Building on `C2` (which already synchronizes `CD-1` strict `TTS > TTR_eff`, Plan `B1`–`B4` prose and appendices, verbatim Appendix C bibliography, and hero SVGs across all 11 edition archives), close remaining pre-`5739dadb` historical prose diffs (such as `index.md` and `appendix-f`), propagate Horizon 1's age-14 epistemic grounding, `P5`, and notation disambiguation freeze across all 11 archives, and regenerate all 11 translated PDFs alongside the frozen `1233`-page English edition.
- **Local Build Ergonomics & Corpus Vectorization (`H2.A`):** Documented host-side Chromium system dependencies (including Snap Chromium's non-hidden workspace requirement for local PDF rendering), standardized a writable `PRE_COMMIT_HOME` export closing `D14` (both checked by `tools/doctor.py`), and populated `384`-d dense embeddings (`BAAI/bge-small-en-v1.5`) across all `1286/1286` `silver.chunks` in `target/lakehouse/` to pair semantic retrieval with full-text search and SQL.
- **Multi-Maintainer Onboarding & Independent Non-Author Blind Reviews:** Onboard `developer` collaborators into the custody role matrix to enable distinct multi-signer Tier-1 and spec-shrinking signoffs, and transition beyond single-owner local self-authoring attestations to distinct post-patch human reviewer commits and independently co-signed blind specialist reviews across formal statistics, logic/systems, philosophy/sources, and institutional red-teaming.
- **Exit Gate:** All 12 web and PDF editions synchronized and parity-verified against the frozen Horizon 1 English baseline (`bec6a41c`), `1286/1286` corpus chunks vectorized and seeded, and the first independently co-signed non-author blind review cycle archived.

## Horizon 3: Archival Releases, Empirical Program & ABI v1 Ecosystem (Next)

- **Tagged Archival Edition Releases:** Publish tagged manuscript, offline-PWA web, and 12-language PDF releases backed by DOI archival snapshots aligned with [`CITATION.cff`](CITATION.cff) and reproducible WASM/AOT bundles, gated on Horizon 2's 12-language freeze and independent blind review.
- **Public Pre-Registration of the Five Canonical Falsifiers:** Launch external pre-registered empirical benchmarks and hoop tests built on the delivered external Tier-E science protocol & anti-pseudoscience adapters for Collapse Propositions 1–3, the five canonical falsifiers ([Chapter 50](book-src/50-methodological-families-reflexivity.md)), and the 10-bits/s cognitive-queue bound ([Chapter 95](book-src/95-collision-at-ten-bits-per-second.md)), keeping unpublished benchmark numbers strictly outside manuscript prose.
- **Additional Reference Consumers on Frozen ABI v1:** Build minimal reference consumers (such as Python, C, or WebWorker hosts) over the frozen linear-memory WASM ABI v1 passing the `60`-vector conformance suite, `AxisMask`/`binding_set_within` parity, and the `14`-point mutation harness while preserving strict separation between ex-post diagnostic folding and per-step control operators.
- **Exit Gate:** Tagged DOI release published, external Tier-E empirical pre-registrations live outside manuscript prose, and multi-language ABI v1 reference consumers verified against conformance vectors and mutation tests.

## Permanent Invariants & Non-Goals

- **Never invert `Book -> Core` authority:** chapters govern appendices, translations, executable cores, formal proofs, and dashboards.
- **Never collapse the Nuclear Triad:** no scalar score, completion percentage, or weighted sum across axes (Reflexive Brake 4).
- **Never turn diagnosis into control:** the ex-post co-diagnostic pair `D_diag = (M_Leontief, Theta_basin)` never acts as an online control law.
- **Never relax provenance or attention bounds:** preserve two-warrant quantitative discipline ([`AGENTS.md`](AGENTS.md) §IV) and respect the 10-bits/s human review budget against Compliance-DoS prose expansion.

## Related Entry Points

- [`README.md`](README.md): repository overview, reading paths, and manuscript map.
- [`AGENTS.md`](AGENTS.md): binding governance, editorial, claim-provenance, and verification contract.
- [`CONTRIBUTING.md`](CONTRIBUTING.md): contributor checklist, custody tiers, and structural gates.
- [`EGM.md`](EGM.md): codebase architecture blueprint, global invariants, and verification commands.
- [`SUMMARY.md`](book-src/SUMMARY.md): complete table of contents across Prologue (`00`), Chapters `01`–`99`, and Appendices `A`–`G`.
- [Appendix B](book-src/appendix-b-architecture-verification.md): trajectory grammar, ordered acceptance predicate, and the 35-quotient `Table B.1`.
- [Appendix F](book-src/appendix-f-manuscript-audit.md): audit map and chapter-by-chapter synopses.
