# Contributing

Contributions must follow the governance and verification contract in [`AGENTS.md`](AGENTS.md) and the manuscript in [`book-src/`](book-src/) (105 chapters and seven appendices). The vocabulary the chapters use is defined in [Appendix E](book-src/appendix-e-lexicon.md) and indexed alphabetically in [Appendix G](book-src/appendix-g-glossary.md); the syntax layer and the 40-quotient (280-configuration: 35 dual meta + 245 intra-stratum) mapping are stated in [Appendix B](book-src/appendix-b-architecture-verification.md); the section-and-chapter audit map and synopses are recorded in [Appendix F](book-src/appendix-f-manuscript-audit.md).

Nothing in `book-src/` is compiled, and what a change to the text has to survive is a contract about the text: every claim carries its warrant in its own sentence, every chapter keeps the same spine, and the tables that other tables depend on stay in agreement. Beside the text the repository also carries a normative core, transcribed from the same productions and checked by the same integration; it has a narrower standing than the text, and the paragraph that states that standing is the one on the core's place in [`AGENTS.md`](AGENTS.md): it is not evidence for any value a chapter quotes, it is not authority over a chapter's definition, and it is not a citation; where the two disagree, the core is what gets repaired.

## 1. The editorial contract

- **Two warrants, stated in the sentence.** A quantitative claim is either a value a named source reports, quoted at that source's own precision, or a result the reader can reproduce from algebra displayed beside it. There is no third class, and no bracketed provenance label. A number whose warrant the sentence leaves unstated is an invented number, whichever chapter carries it.
- **Sources travel with the paragraph.** When a paragraph is rewritten, its citations move with it. No citation is dropped because the sentence around it lost its number, and no source is credited with a claim it does not support. Where the argument needs more than the sources will carry, the text states the limit of what it knows instead of closing the gap.
- **The manuscript cites sources, not machinery.** No chapter, appendix or root document names a file or module path, a package directory, a build or test invocation, a binary or flag, a data file or archive, a helper script, an internal claim identifier, a random seed, or a block reproducing program output. The editor's rule is to delete the token, keep the argument, and never invent a replacement number to keep a sentence alive.
- **The spine.** Every chapter from `01` to `104` opens on its `# ` title, carries exactly three numbered outcomes under its outcome heading, and closes with exactly one bridge that hands the argument to the next chapter by name. Exercises remain retired from chapter prose in favor of the interactive companion: no chapter carries an `## Exercises` section. Numbering is dense, and the outcomes are the first numbered list under their heading, so a counter stops at the first blank line after the block rather than scanning the section.
- **The Part V blockquotes are authoritative.** Chapters `51`–`55` (`Stratum 0`) open with `> Meta-Quotient S0Rj …` matching Table B.0a (`35` stratum-triples, zero eighth guard site). Every chapter from `56` to `90` opens with the quotient blockquote (`> Quotient SiRj …`) naming its stratum, anchor site, Vandermonde exposure regime, signatures, and fiber count. Table B.1 of Appendix B must agree with it line by line for all thirty-five rows, and the mapping is monotone, so a table re-derived from chapter numbering alone reproduces it, which is why the table is checked against the blockquotes and not against the numbering.
- **Figures.** Every image lives in `book-src/figures/` and is referenced by at least one chapter, and every referenced figure exists. A figure duplicates no text: it carries the relation, and the prose carries the argument for it.
- **Appendices carry no spine.** Appendix B's table and Appendix D's ledger table are the only tables whose cells are contract-bearing. Appendix E, Appendix F, and Appendix G are reading aids and carry no verdict.
- **Authority runs from chapter to appendix.** Where an appendix and a chapter disagree about a definition, the chapter governs and the appendix is corrected, because the chapter is where the claim, its source and its derivation sit side by side.

## 2. Structural verification

The ten checks of [AGENTS.md](AGENTS.md) section V are what a change has to pass. Each is a reading of the text, and a contributor who cannot run one by hand should not claim it passes.

| Check | What fails it |
| :--- | :--- |
| Apparatus scan | Any occurrence of the forbidden tokens listed in section 1, in `book-src/` or a root document |
| Spine | A chapter with zero or two bridges, with a numbered outcome list that is not exactly three long, or with an `## Exercises` section, retired from chapter prose in favor of the interactive companion |
| Links | Any relative target that does not resolve after percent-decoding, including targets whose path carries an encoded space |
| Figures | An image in `book-src/figures/` that no chapter references, or a reference to an image that is not there |
| Table B.1 parity | A row of Appendix B disagreeing with a quotient blockquote or with the fiber decomposition of the chapter it points at, in stratum, anchor site, regime, signatures, or fiber count |
| Ledger parity | A row of Appendix D naming a source absent from the Appendix C bibliography, or carrying a numeric cell the source does not report |
| Numeral census | Not a gate: it lists every line after the title that carries a numeral with no citation year, no math span and no editorial purpose, and a human justifies each one |
| Published surface | A Part V chapter page missing its masthead or disagreeing internally across its masthead quotient label (`SiRj`), chapter/anchor/regime token, fiber count, and `Quotient SiRj` blockquote |
| Concordance | Missing canonical string or any occurrence of a forbidden contradicting variant across `book-src/` |
| Guard-site cardinality | Missing `T1`–`T7` enumeration in Table E.1, incomplete Vandermonde exhaustion of $\binom{7}{3}=35$ triples per stratum ($7 \times 35 = 245$ configurations) or duplicate stratum anchor designations in Table B.1, quotient/fiber mismatch in a blockquote, or forbidden footing phrases |

Two consequences follow for how a change is prepared. First, the census and the parity checks flag candidates rather than verdicts, so a passing run is not a proof that the prose is right, only that nothing structural broke. Second, a change that adds a source has to add it in three places at once: the sentence that carries the claim, the bibliography entry with the year and volume the source itself reports, and the ledger row if the claim carries a number.

## 3. Reading and rendering the book

The manuscript is read as markdown. The table of contents in [`SUMMARY.md`](book-src/SUMMARY.md) names every chapter and appendix, and it must agree with each file's own title line, so a retitled appendix is retitled in the table of contents in the same change.

A rendered copy can be produced by the renderer configured in `book.toml`, which reads `book-src/`, the theme in `theme/` and the math configuration at the repository root. The rendered tree is not part of the contribution: it is ignored, it is regenerated from the sources, and no claim in the manuscript may depend on it.

- **Local preview with live reload.** Serving the bare rendered tree omits the offline typesetting payload, interactive web modules, and PWA shell; use the local preview wrapper documented in the tooling overview to serve the hydrated web book with live reload.

- **Local PDF rendering and headless browser dependencies.** Building local PDF editions requires the configured book renderer, a runnable Chromium-family browser with its system shared libraries, and a lossless PDF stream compactor. Under strict Snap confinement, hidden directory segments (starting with `.`) are blocked, so both the repository checkout and its build output directory must sit under a non-hidden path.
- **Writable pre-commit cache.** If the default cache directory is root-owned or read-only, configure a persistent user-writable pre-commit cache directory before running hooks or commits; see the tooling environment diagnostics contract for full browser, path-visibility, and cache checks.
- **Offline Lakehouse vectorization.** Rebuilding the downstream Medallion Lakehouse with offline dense embeddings and refreshing its generated catalog summary are documented in the Lakehouse and Helm tooling contracts.

## 4. Human-gated paths

Any retitling of an appendix or of a chapter in `SUMMARY.md` requires explicit human confirmation with the inline diff in the request. Other `book-src/` edits follow the contract above plus the custody-tier and `Human-T1-Signoff` gates in section 5.

## 5. AI-assisted authoring, custody tiers, and human vintages

Separate invariant cores (math, theorems, citations, specs) from periphery; isolate drafting, checks, blind audits, and human framing without inventing claims or padding prose. Author nuclei, openings, and bridges manually; enable hooks and template; set `Authorship-Vintage` (`ai-audit-only` only in `reports/reviews/`), `Custody-Tier`, `Oracle-Verified` (post-patch non-author `blind-review`), and non-author `Human-T1-Signoff` (`>= 2` when narrowing specs or oracles).

## 6. Licensing

Documentation contributions are licensed under CC BY 4.0 ([`LICENSE-TEXT`](LICENSE-TEXT)) and the theme assets under MIT ([`LICENSE`](LICENSE)). The vendored typesetting payload under `theme/mathjax/` keeps its upstream Apache-2.0 license ([`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md)); a contribution must not relicense it.
