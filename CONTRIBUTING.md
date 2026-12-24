# Contributing

Contributions must follow the governance and verification contract in [`AGENTS.md`](AGENTS.md) and the active `canonical-64` manuscript in [`book-src/`](book-src/) (Prologue `00`, sixty-four numbered chapters across eight thematic books `01`–`64`, Epilogue `65`, and seven appendices `A`–`G`, all version `1.0`). The vocabulary, dual-axis map, and collision-free global symbols are defined in [Appendix E](book-src/appendix-e-lexicon.md) and indexed alphabetically with historical cases in [Appendix G](book-src/appendix-g-glossary.md); the syntax layer and complete `35 + 245 = 280` combinatorial atlas reside exclusively in [Appendix B](book-src/appendix-b-architecture-verification.md); chapter-by-chapter analytical synopses and strategic reading paths are recorded in [Appendix F](book-src/appendix-f-manuscript-audit.md).

Nothing in `book-src/` is compiled, and what a change to the text has to survive is a contract about the text: every claim carries its warrant in its own sentence, every chapter keeps the same spine, and the tables that other tables depend on stay in agreement. Beside the text the repository also carries a normative core, transcribed from the same productions and checked by the same integration; it has a narrower standing than the text, and the paragraph that states that standing is the one on the core's place in [`AGENTS.md`](AGENTS.md): it is not evidence for any value a chapter quotes, it is not authority over a chapter's definition, and it is not a citation; where the two disagree, the core is what gets repaired.

## 1. The editorial contract

- **Two warrants, stated in the sentence.** A quantitative claim is either a value a named source reports, quoted at that source's own precision, or a result the reader can reproduce from algebra displayed beside it. There is no third class, and no bracketed provenance label. A number whose warrant the sentence leaves unstated is an invented number, whichever chapter carries it.
- **Sources travel with the paragraph.** When a paragraph is rewritten, its citations move with it. No citation is dropped because the sentence around it lost its number, and no source is credited with a claim it does not support. Where the argument needs more than the sources will carry, the text states the limit of what it knows instead of closing the gap.
- **The manuscript cites sources, not machinery.** No chapter, appendix or root document names a file or module path, a package directory, a build or test invocation, a binary or flag, a data file or archive, a helper script, an internal claim identifier, a random seed, or a block reproducing program output. The editor's rule is to delete the token, keep the argument, and never invent a replacement number to keep a sentence alive.
- **The Two-Layer chapter spine.** Every numbered chapter from `01` to `64` opens on its `# ` title, carries an opening `> ` epigraph blockquote, separates technical derivations into an optional closing `## Formal Note`, and closes with exactly one `## Bridge` handing the argument to the next chapter by name. Both `## By the end of this chapter you can` and `## Exercises` are retired from chapter prose in favor of the offline interactive strategic laboratory and companion. Prologue `00`, Epilogue `65`, book framing pages, and Appendices `A`–`G` carry no `## Bridge` spine.
- **No quotient blockquotes in chapters.** Chapters `00`–`65` must not carry any `> Quotient`, `> Meta-Quotient`, or `> Layer NN of Part V` blockquote; the entire `280`-configuration combinatorial atlas (`Table B.0a`, `Table B.0b`, and `Table B.1`–`Table B.3`) resides exclusively in [Appendix B](book-src/appendix-b-architecture-verification.md), adding zero eighth guard sites (`T0`/`T8` prohibited).
- **Figures.** Every image lives in `book-src/figures/` and is referenced by at least one chapter, and every referenced figure exists. A figure duplicates no text: it carries the relation, and the prose carries the argument for it.
- **Appendices carry no spine.** Appendix B's table and Appendix D's ledger table are the only tables whose cells are contract-bearing. Appendix E, Appendix F, and Appendix G are reading aids and carry no verdict.
- **Authority runs from chapter to appendix.** Where an appendix and a chapter disagree about a definition, the chapter governs and the appendix is corrected, because the chapter is where the claim, its source and its derivation sit side by side.

### Corpus reconstruction

The entire repository remains version `1.0` after the completed atomic cutover to the `canonical-64` English matrix layout governed by [`AGENTS.md`](AGENTS.md) section VII, with the pre-reconstruction one-hundred-and-five-chapter corpus preserved under its immutable archive tag. The Two-Layer chapter contract, collision-free notation, unchanged two-warrant provenance, strict isolation of outward *mētis* from internal records, and expanded six-row §V-9 concordance table are live on `main`. All eleven translated editions under `translations/` are synchronized on the active `canonical-64` `1.0` layout.

## 2. Structural verification

The ten checks of [AGENTS.md](AGENTS.md) section V are what a change has to pass. Each is a reading of the text, and a contributor who cannot run one by hand should not claim it passes.

| Check | What fails it |
| :--- | :--- |
| Apparatus scan | Any occurrence of the forbidden tokens listed in section 1, in `book-src/` or a root document |
| Spine | A chapter `01`–`64` missing its opening `> ` epigraph, carrying zero or two bridges, reintroducing `## By the end of this chapter you can` or `## Exercises`, or carrying any stray quotient blockquote |
| Links | Any relative target that does not resolve after percent-decoding, including targets whose path carries an encoded space |
| Figures | An image in `book-src/figures/` that no chapter references, or a reference to an image that is not there |
| Appendix B Atlas parity | Incomplete `Table B.0a`/`B.0b` (`35`) or `Table B.1`–`B.3` (`245`) exhaustion in Appendix B, duplicate stratum anchor designations, any stray chapter quotient blockquote in `00`–`65`, or `SUMMARY.md` heading drift |
| Ledger parity | A row of Appendix D naming a source absent from the Appendix C bibliography, or carrying a numeric cell the source does not report |
| Numeral census | Not a gate: it lists every line after the title that carries a numeral with no citation year, no math span and no editorial purpose, and a human justifies each one |
| Published surface | A numbered page `00`–`65` carrying a stray quotient blockquote, or a chapter `01`–`64` missing its Book masthead SVG or disagreeing across `aria-label` and visible `<text>` labels |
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
