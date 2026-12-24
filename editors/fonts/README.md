# Stochology Custom Typefaces (`editors/fonts/`)

Design language: **Incised Archer Neo-Humanist** (SIL Open Font License 1.1, see [`OFL.txt`](./OFL.txt)).

## 1. Static `666 nm` Fonts for Zed (`src/build_fonts.py`)

Compiled into `dist/` (16 `.ttf` files, fixed at the canonical **`666 nm`** balance):

- **`Skopos Stochs`** (Code, fixed-pitch `540` UPM, 519 glyphs): `Light` (300), `Light Italic`, `Regular` (400), `Italic`, `Medium` (500), `SemiBold` (600), `Bold` (700), `Bold Italic`. Includes `GSUB calt` (35+ programming/logic ligatures) and `zero`.
- **`Telos Stochs`** (UI, proportional, 483 glyphs): `Light` (300) through `Bold` (700) plus true italics, double-story humanist `g` (upright), tabular numerals (`560` UPM), `GPOS kern`, and `zero`.
- **Script coverage**: Printable ASCII, Latin-1/PT-BR/European/IAST diacritics, Greek (monotonic & polytonic), full Russian & Slavic Cyrillic (with cursive italic `г/и/п/т`), Lean 4 / math / logic operators, arrows, geometric shapes, superscripts/subscripts, box drawing, and Stochology PUA emblems (`U+E0A0–E0A2`).

```bash
uv run --no-project --with skia-pathops --with fonttools --with pillow \
  python3 editors/fonts/src/build_fonts.py --verify
```

## 2. Spectral Variable Fonts for the Web Book (`src/build_variable_fonts.py`)

Fixed-topology TrueType quadratic masters (`OVERLAP_SIMPLE`, zero boolean CSG) across **12 masters** (`SPEC ∈ {360, 525, 666, 700}` × `wght ∈ {300, 400, 700}`), compiled with `fontTools.varLib` + Brotli WOFF2 directly into `book-src/fonts/`:

| Variable Font | WOFF2 Output | Axes | Role |
| :--- | :--- | :--- | :--- |
| `Telos Stochs Spectral` (upright) | `book-src/fonts/telos-stochs-spectral.woff2` | `SPEC 360..700` (default `666`), `wght 300..700` | Web book prose & UI |
| `Telos Stochs Spectral` (italic) | `book-src/fonts/telos-stochs-spectral-italic.woff2` | `SPEC 360..700`, `wght 300..700` | Cursive italics (incl. Cyrillic) |
| `Skopos Stochs Spectral` (mono) | `book-src/fonts/skopos-stochs-spectral.woff2` | `SPEC 360..700`, `wght 300..700` | Fixed `540` UPM code & `calt` ligatures |

Chromatic scale behavior:

- **`700 nm` (Red — warm editorial humanist):** wider stance (`1.06×`), stronger calligraphic contrast (`stem_h/stem_v = 0.72`), oval bowls (`k = 0.54`), flared stems (`+14`), softer diamond dots, expansive tails.
- **`666 nm` (Canonical T7 default):** exact match to the static Zed fonts (`1.00×`, `0.835`, `k = 0.60`, flare `+3`).
- **`525 nm` (Green — architectural grotesk):** balanced stance (`0.96×`, `0.90`, `k = 0.67`, flat stems `0`).
- **`360 nm` (Ultraviolet — condensed crystalline/laser):** narrow stance (`0.88×`), near-monoline contrast (`0.97`), high-superellipse squircle bowls (`k = 0.78`), bevel terminals (`-10`), needle dots.

Non-Western multi-script adaptation (driven live by `theme/pwa/spectrum.js` + `theme/book.css`):

- **Russian (`ru`) & Greek**: native `SPEC` variable outlines.
- **Arabic (`ar`)**: warm `700–560 nm` (`Noto Naskh Arabic`) ↔ cool `559–360 nm` (`Noto Sans Arabic`), continuous `font-weight` (`320–455` / `580–700`) and `word-spacing`, `letter-spacing: 0` to preserve cursive joining.
- **Devanagari (`hi`/`sa`)**: warm `Noto Serif Devanagari` ↔ cool `Noto Sans Devanagari`, continuous weight and `word-spacing`, `letter-spacing: 0` to preserve *shirorekha*.
- **Simplified Chinese (`zh-CN`/`lzh`)**: warm Songti/Serif ↔ cool Heiti/Sans + continuous weight and subtle tracking.
- **Japanese (`ja`)**: warm Mincho/Serif (`palt: 0`) ↔ cool Gothic/Sans (`palt: 1`) + continuous weight and subtle tracking.

```bash
uv run --no-project --with fonttools --with brotli --with pillow \
  python3 editors/fonts/src/build_variable_fonts.py --verify
```

Visual specimens are saved under `specimens/` (including `spectral-morph-360-700nm.png` and `font-benchmark-comparison.png`).
